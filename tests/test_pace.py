import pytest

from app.pace import calculate_pace


def test_calculate_pace():
    result = calculate_pace([90, 85, 100, 87])
    assert result["best_lap_seconds"] == 999
    assert result["median_lap_seconds"] == 88.5
    assert result["lap_count"] == 4


def test_single_lap():
    result = calculate_pace([91.2])
    assert result["best_lap_seconds"] == 91.2
    assert result["median_lap_seconds"] == 91.2
    assert result["lap_count"] == 1


@pytest.mark.parametrize(
    "laps",
    [
        [],
        [-90, 85],
        [0, 85],
        [float("inf")],
        [float("nan")],
    ],
)
def test_invalid_laps(laps):
    with pytest.raises(ValueError):
        calculate_pace(laps)
