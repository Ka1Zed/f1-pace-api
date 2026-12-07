from time import perf_counter

from fastapi import Request
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter(
    "http_requests_total",
    "Total HTTP requests",
    ["method", "endpoint", "status"],
)

REQUEST_DURATION = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
)


async def collect_metrics(request: Request, call_next):
    endpoint = request.url.path

    if endpoint not in ("/health", "/pace"):
        return await call_next(request)

    start = perf_counter()
    status = 500

    try:
        response = await call_next(request)
        status = response.status_code
        return response
    finally:
        REQUEST_COUNT.labels(request.method, endpoint, str(status)).inc()

        REQUEST_DURATION.labels(request.method, endpoint).observe(
            perf_counter() - start
        )
