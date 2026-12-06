import math
from statistics import median


def calculate_pace(lap_times_seconds: list[float]) -> dict[str, float | int]:
    if not lap_times_seconds:
        raise ValueError("Список должен быть не пустым")

    if not all(x > 0 and math.isfinite(x) for x in lap_times_seconds):
        raise ValueError("Числа должны быть положительными и конечными")

    best_lap_seconds = min(lap_times_seconds)
    median_lap_seconds = median(lap_times_seconds)
    lap_count = len(lap_times_seconds)
    return {
        "best_lap_seconds": best_lap_seconds,
        "median_lap_seconds": median_lap_seconds,
        "lap_count": lap_count,
    }
