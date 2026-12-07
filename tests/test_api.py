import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_pace():
    response = client.post(
        "/pace",
        json={"lap_times_seconds": [90, 85, 100, 87]},
    )

    assert response.status_code == 200
    assert response.json() == {
        "best_lap_seconds": 85,
        "median_lap_seconds": 88.5,
        "lap_count": 4,
    }


@pytest.mark.parametrize(
    "payload",
    [
        {"lap_times_seconds": []},
        {"lap_times_seconds": [-90, 85]},
        {"lap_times_seconds": [0, 85]},
        {"lap_times_seconds": ["abc", 90]},
        {},
    ],
)
def test_invalid_pace(payload):
    response = client.post("/pace", json=payload)
    assert response.status_code == 422


def test_metrics():
    client.get("/health")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "http_requests_total" in response.text
    assert "http_request_duration_seconds_bucket" in response.text
