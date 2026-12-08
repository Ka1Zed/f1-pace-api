# F1 Pace API

A REST API for Formula 1 race pace analysis with automated testing, CI/CD, Docker containerization, monitoring and load testing.

**Author:** Konstantin Zharenov  
**University:** Innopolis University  
**Course:** Introduction to DevOps

![CI](https://github.com/Ka1Zed/f1-pace-api/actions/workflows/ci.yml/badge.svg)

## About

This project extends my original [F1 Pace Analysis](https://github.com/Ka1Zed/f1-pace) project by exposing race pace calculations through a REST API.

The service calculates the fastest lap, median lap time and total number of laps. Invalid input is rejected with HTTP 422.

The original analysis, including tyre degradation and FastF1 data processing, is preserved in [README.analysis.md](README.analysis.md).

## Technology stack

| Component | Technology |
|---|---|
| Application | Python 3.12, FastAPI, Pydantic |
| Testing | pytest, HTTPX |
| Code quality | Ruff |
| CI/CD | GitHub Actions |
| Containers | Docker, Docker Compose |
| Registry | GitHub Container Registry |
| Monitoring | Prometheus, Grafana, Alertmanager |
| Logging | Grafana Alloy, Loki |
| Security | Gitleaks, pip-audit, Trivy |
| Load testing | Locust |

The API performs calculations on supplied lap times. It does not download Formula 1 data or predict tyre wear.

## Architecture

```mermaid
flowchart LR
    Client --> API[FastAPI]
    Locust --> API
    API --> Logic[Race pace calculation]
    Prometheus -->|Scrape metrics| API
    Grafana -->|Query| Prometheus
    GitHub --> CI[GitHub Actions]
    CI --> GHCR[Container Registry]
```

## Quick start

Requirements: Git, Docker and Docker Compose.

```bash
git clone https://github.com/Ka1Zed/f1-pace-api.git
cd f1-pace-api
docker compose up --build -d
docker compose ps
```

| Service | Address |
|---|---|
| Swagger UI | http://localhost:8000/docs |
| Health check | http://localhost:8000/health |
| Application metrics | http://localhost:8000/metrics |
| Prometheus | http://localhost:9090 |
| Grafana dashboard | http://localhost:3000/d/f1-pace |

Grafana is automatically configured with a Prometheus data source and a monitoring dashboard. No manual configuration or login is required for local viewing.

Stop the infrastructure:

```bash
docker compose --profile logs down
```

## API examples

### GET /health

```bash
curl http://localhost:8000/health
```

Response (HTTP 200):

```json
{"status": "ok"}
```

### POST /pace

```bash
curl -X POST http://localhost:8000/pace \
  -H "Content-Type: application/json" \
  -d '{"lap_times_seconds": [90, 85, 100, 87]}'
```

Response (HTTP 200):

```json
{
  "best_lap_seconds": 85.0,
  "median_lap_seconds": 88.5,
  "lap_count": 4
}
```

### Invalid input

```bash
curl -i -X POST http://localhost:8000/pace \
  -H "Content-Type: application/json" \
  -d '{"lap_times_seconds": [-90, 85]}'
```

Expected status: HTTP 422.

## Local development

Use Python 3.12 and an isolated Python environment.

```bash
python -m pip install -r requirements.txt
python -m pip install -r requirements-dev.txt

python -m uvicorn app.main:app --reload
```

## Tests and code quality

```bash
python -m pytest -v
ruff check app tests monitoring/alertmanager/receiver.py
ruff format --check app tests monitoring/alertmanager/receiver.py
```

The project contains 15 automated test cases covering calculations, validation, HTTP endpoints and application metrics.

## CI/CD

GitHub Actions runs tests and code quality checks on pushes and pull requests targeting the main branch.

Version tags trigger a separate workflow that builds and publishes Docker images for linux/amd64 and linux/arm64.

Release publication requires successful security and test deployment workflows.

Published images are available in [GHCR](https://github.com/users/Ka1Zed/packages/container/package/f1-pace-api).

```bash
docker pull ghcr.io/ka1zed/f1-pace-api:v0.3.0
```

## Monitoring

Prometheus collects application metrics every five seconds.

The Grafana dashboard displays:

- Total HTTP requests
- Requests per second
- p95 request latency
- HTTP errors
- API scrape availability

![Grafana monitoring](reports/screenshots/grafana-after-load.png)

## Load testing

Start the infrastructure and install the load testing dependency:

```bash
python -m pip install -r requirements-load.txt

RUN_DIR="reports/local-runs/$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$RUN_DIR"

python -m locust --headless \
  --host http://localhost:8000 \
  -u 20 -r 5 -t 2m \
  --csv "$RUN_DIR/results" \
  --html "$RUN_DIR/report.html"
```

Results obtained on December 7, 2026:

| Metric | Result |
|---|---:|
| Virtual users | 20 |
| Requests | 2337 |
| Unexpected failures | 0 |
| Throughput | 19.79 req/s |
| Average response time | 6.53 ms |
| p95 response time | 11 ms |
| p99 response time | 15 ms |
| Maximum response time | 44.84 ms |

Expected HTTP 422 responses are treated as successful validation checks by Locust.

These results describe the tested local workload, not the maximum capacity of the application.

## Final release

Version v0.3.0 was published on December 8, 2026.
The release workflow completed all security, deployment,
testing and publication jobs.

- [Release workflow](https://github.com/Ka1Zed/f1-pace-api/actions/runs/48115785258)
- [Container registry](https://github.com/users/Ka1Zed/packages/container/package/f1-pace-api)
- [Release verification](reports/release/v0.3.0-verification.log)

The published image was pulled without authentication
and deployed by digest from a clean checkout of v0.3.0.

## Project report

See [REPORT.md](REPORT.md) for the course requirements, implementation details and verification evidence.

## Additional documentation

- [Infrastructure architecture](INFRASTRUCTURE.md)
- [Development guidelines](CONTRIBUTING.md)
- [DevOps journal](DEVOPS_JOURNAL.md)
- [Security audit](reports/security/README.md)
- [Deployment and rollback](reports/deployment/README.md)
- [Incident report](reports/incident/README.md)

## Alerting and centralized logging

The default Docker Compose stack includes Prometheus,
Grafana, Alertmanager and a local webhook receiver.

To enable centralized logging:

```bash
docker compose --profile logs up --build -d
```

Grafana Alloy collects logs from the selected project
containers and sends them to Loki.

- Grafana: http://localhost:3000
- Prometheus Alerts: http://localhost:9090/alerts
- Alertmanager: http://localhost:9093

The dashboard includes API logs and incident notifications.
Loki panels require the optional logs profile.

The logs profile accesses the Docker socket and is intended
for trusted local development only.

See the [incident report](reports/incident/README.md)
for the controlled failure and recovery experiment.

## Deployment and rollback

To deploy a published version:

```bash
bash scripts/deploy.sh ghcr.io/ka1zed/f1-pace-api:v0.3.0
```

For an exact deployment, use an immutable image digest
instead of a mutable tag. The script reuses a locally
available image and pulls it if missing.

Rollback is performed by deploying the previous image.
Container replacement may cause brief downtime.
Automatic rollback is not implemented.

See [deployment experiments](reports/deployment/README.md).

The Loki panels require the logs profile. Alloy accesses
the Docker API through the Docker socket. A read-only
socket mount does not restrict Docker API operations.
Use this profile only in a trusted local environment.
