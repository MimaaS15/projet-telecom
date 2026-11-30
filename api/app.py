import os
from pathlib import Path
from threading import Lock
from time import perf_counter

import joblib
import pandas as pd
from azure.monitor.opentelemetry import configure_azure_monitor
from fastapi import FastAPI
from opentelemetry import metrics as otel_metrics
from pydantic import BaseModel, ConfigDict, Field

MODEL_VERSION = "1.0.0"
if os.getenv("APPLICATIONINSIGHTS_CONNECTION_STRING"):
    configure_azure_monitor()
meter = otel_metrics.get_meter("dscc.telecom")
inference_count = meter.create_counter("telecom.inferences", unit="{client}")
model_latency = meter.create_histogram("telecom.model.duration", unit="ms")
started = perf_counter()
model = joblib.load(Path(__file__).resolve().parents[1] / "model/model-1.0.0.joblib")
load_ms = (perf_counter() - started) * 1000
app = FastAPI(title="Telco Churn", version="1.0.0")
metrics_lock = Lock()
calls = 0
total_ms = 0.0


class Client(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)
    customerID: str = Field(min_length=1)
    gender: str
    SeniorCitizen: int = Field(ge=0, le=1)
    Partner: str
    Dependents: str
    tenure: int = Field(ge=0)
    PhoneService: str
    MultipleLines: str
    InternetService: str
    OnlineSecurity: str
    OnlineBackup: str
    DeviceProtection: str
    TechSupport: str
    StreamingTV: str
    StreamingMovies: str
    Contract: str
    PaperlessBilling: str
    PaymentMethod: str
    MonthlyCharges: float = Field(ge=0)
    TotalCharges: float | None = Field(ge=0)


class Batch(BaseModel):
    clients: list[Client] = Field(min_length=1, max_length=1000)


@app.get("/health")
def health():
    return {"status": "ok", "model_load_ms": load_ms}


@app.get("/version")
def version():
    return {"api_version": app.version, "model_version": MODEL_VERSION,
            "commit": os.getenv("GIT_SHA", "local")}


@app.get("/metrics")
def metrics():
    with metrics_lock:
        return {"predict_calls": calls, "mean_latency_ms": total_ms / calls if calls else 0}


@app.post("/predict")
def predict(batch: Batch):
    global calls, total_ms
    started = perf_counter()
    rows = [client.model_dump(exclude={"customerID"}) for client in batch.clients]
    features = pd.DataFrame(rows).astype({"TotalCharges": "float64"})
    scores = model.predict_proba(features)[:, 1]
    elapsed = (perf_counter() - started) * 1000
    inference_count.add(len(batch.clients))
    model_latency.record(elapsed)
    with metrics_lock:
        calls += 1
        total_ms += elapsed
    return {
        "model_version": MODEL_VERSION,
        "latency_ms": elapsed,
        "predictions": [
            {"customerID": client.customerID, "churn_probability": float(score),
             "prediction": int(score >= 0.5)}
            for client, score in zip(batch.clients, scores, strict=True)
        ],
    }
