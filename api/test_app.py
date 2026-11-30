import csv
from pathlib import Path

from fastapi.testclient import TestClient

from api.app import app

client = TestClient(app)
EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def payload(filename):
    with (EXAMPLES / filename).open() as csv_file:
        return {"clients": list(csv.DictReader(csv_file))}


def test_predict_valid_batch():
    response = client.post("/predict", json=payload("valid.csv"))
    assert response.status_code == 200
    data = response.json()
    assert data["model_version"] == "1.0.0"
    assert len(data["predictions"]) == 3
    assert all(0 <= row["churn_probability"] <= 1 for row in data["predictions"])


def test_predict_invalid_batch():
    assert client.post("/predict", json=payload("invalid.csv")).status_code == 422


def test_predict_missing_body():
    assert client.post("/predict").status_code == 422


def test_version_exposes_commit():
    response = client.get("/version")
    assert response.status_code == 200
    assert response.json()["commit"]
