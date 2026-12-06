from pydantic import BaseModel


class PaceRequest(BaseModel):
    lap_times_seconds: list[float]
