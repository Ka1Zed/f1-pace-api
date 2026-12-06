from fastapi import FastAPI, HTTPException

from app.pace import calculate_pace
from app.schemas import PaceRequest

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/pace")
def pace(request: PaceRequest):
    try:
        return calculate_pace(request.lap_times_seconds)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
