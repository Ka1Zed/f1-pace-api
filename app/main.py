from fastapi import FastAPI, HTTPException, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

from app.metrics import collect_metrics
from app.pace import calculate_pace
from app.schemas import PaceRequest

app = FastAPI(title="F1 Pace API")

app.middleware("http")(collect_metrics)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/pace")
def pace(request: PaceRequest):
    try:
        return calculate_pace(request.lap_times_seconds)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e


@app.get("/metrics", include_in_schema=False)
def metrics():
    return Response(
        content=generate_latest(),
        media_type=CONTENT_TYPE_LATEST,
    )
