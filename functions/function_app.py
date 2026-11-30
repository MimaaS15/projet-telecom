import csv
import hashlib
import io
import json
import logging
import os
from datetime import UTC, datetime
from functools import lru_cache
from urllib.parse import unquote, urlsplit

import azure.functions as func
import httpx
from azure.core.exceptions import ResourceExistsError
from azure.cosmos import CosmosClient
from azure.identity import DefaultAzureCredential
from azure.storage.blob import BlobServiceClient
from azure.storage.queue import BinaryBase64EncodePolicy, QueueClient

logger = logging.getLogger(__name__)
app = func.FunctionApp()
http = httpx.Client(timeout=45)
LIMIT = 512 * 1024
COLUMNS = {"customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure", "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity", "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV", "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod", "MonthlyCharges", "TotalCharges"}


@lru_cache
def storage():
    return BlobServiceClient(os.environ["BLOB_URL"], DefaultAzureCredential())


@lru_cache
def queue():
    return QueueClient(
        os.environ["QUEUE_URL"], "inference-requests",
        credential=DefaultAzureCredential(),
        message_encode_policy=BinaryBase64EncodePolicy(),
    )


@lru_cache
def results():
    db = CosmosClient(os.environ["COSMOS_URL"], credential=DefaultAzureCredential())
    return db.get_database_client("pipeline").get_container_client("inferences")


def parse_csv(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig")), strict=True)
    if set(reader.fieldnames or []) != COLUMNS or len(reader.fieldnames) != len(COLUMNS):
        raise ValueError("Colonnes CSV incorrectes")
    rows = []
    for row in reader:
        if None in row or any(value is None for value in row.values()):
            raise ValueError("Nombre de champs incorrect")
        clean = {key: value.strip() for key, value in row.items()}
        if any(not value for key, value in clean.items() if key != "TotalCharges"):
            raise ValueError("Champ obligatoire vide")
        if int(clean["SeniorCitizen"]) not in (0, 1) or int(clean["tenure"]) < 0:
            raise ValueError("Âge ou ancienneté invalide")
        for key in ("MonthlyCharges", "TotalCharges"):
            if key == "TotalCharges" and not clean[key]:
                clean[key] = None
                continue
            if not 0 <= float(clean[key]) < float("inf"):
                raise ValueError("Montant invalide")
        rows.append(clean)
        if len(rows) > 1000:
            raise ValueError("Plus de 1000 clients")
    if not rows:
        raise ValueError("Fichier vide")
    return rows


def source(name, etag):
    """Relire la version exacte qui a déclenché Event Grid."""
    container = storage().get_container_client("input")
    for item in container.list_blobs(name_starts_with=name, include=["versions"]):
        if item.name == name and item.etag.strip('"') == etag.strip('"'):
            return container.get_blob_client(name, version_id=item.version_id)
    raise LookupError("Version source introuvable")


@app.event_grid_trigger(arg_name="event")
def dispatcher(event: func.EventGridEvent):
    data = event.get_json()
    name = unquote(urlsplit(data["url"]).path.split("/", 2)[2])
    etag = data["eTag"]
    identity = hashlib.sha256(json.dumps([name, etag]).encode()).hexdigest()
    blob = source(name, etag)
    try:
        if not name.lower().endswith(".csv") or data["contentLength"] > LIMIT:
            raise ValueError("Extension ou taille invalide")
        parse_csv(blob.download_blob().readall())
    except (ValueError, UnicodeError, csv.Error) as error:
        original = storage().get_blob_client("rejected", f"{identity}/original.csv")
        try:
            original.upload_blob(blob.download_blob().chunks(), overwrite=False)
        except ResourceExistsError:
            pass
        motif = storage().get_blob_client("rejected", f"{identity}/motif.json")
        try:
            motif.upload_blob(json.dumps({"fileName": name, "etag": etag,
                                          "reason": str(error)}), overwrite=False)
        except ResourceExistsError:
            pass
        logger.warning("CSV rejeté %s : %s", name, error)
        return
    queue().send_message(json.dumps({
        "id": identity, "fileName": name, "etag": etag,
        "size": data["contentLength"], "timestamp": event.event_time.isoformat(),
    }).encode())


@app.queue_trigger(arg_name="message", queue_name="inference-requests", connection="QueueConnection")
def worker(message: func.QueueMessage):
    job = json.loads(message.get_body())
    name, identity = job["fileName"], job["id"]
    output = storage().get_blob_client("output", f"{identity}.json")
    if not output.exists():
        rows = parse_csv(source(name, job["etag"]).download_blob().readall())
        response = http.post(os.environ["API_URL"].rstrip("/") + "/predict", json={"clients": rows})
        response.raise_for_status()
        try:
            output.upload_blob(json.dumps({"fileName": name, **response.json()}), overwrite=False)
        except ResourceExistsError:
            pass
    result = json.loads(output.download_blob().readall())
    predictions = result["predictions"]
    results().upsert_item({
        "id": identity, "fileName": name, "timestamp": datetime.now(UTC).isoformat(),
        "count": len(predictions), "atRisk": sum(row["prediction"] for row in predictions),
        "highestRisk": max(predictions, key=lambda row: row["churn_probability"]),
        "latencyMs": result["latency_ms"], "modelVersion": result["model_version"],
    })
    logger.info(json.dumps({"event": "telecom.persisted", "id": identity, "fileName": name,
                            "clients": len(predictions), "latencyMs": result["latency_ms"]}))


@app.route(route="recent", methods=["GET"], auth_level=func.AuthLevel.ANONYMOUS)
def recent(request: func.HttpRequest):
    del request
    rows = results().query_items(
        "SELECT TOP 20 c.fileName, c.timestamp, c.count, c.atRisk, c.highestRisk, "
        "c.latencyMs, c.modelVersion FROM c ORDER BY c.timestamp DESC",
        enable_cross_partition_query=True,
    )
    return func.HttpResponse(json.dumps(list(rows)), mimetype="application/json")
