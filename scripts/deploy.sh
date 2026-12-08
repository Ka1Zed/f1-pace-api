
#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")/.."

if [ "$#" -ne 1 ]; then
    echo "Usage: $0 IMAGE"
    exit 1
fi

export API_IMAGE="$1"

echo "Deploying $API_IMAGE"

docker image inspect "$API_IMAGE" >/dev/null 2>&1 \
    || docker pull "$API_IMAGE"

docker compose \
    -f docker-compose.yml \
    -f compose.deploy.yml \
    up -d --no-build --pull missing --wait --wait-timeout 120

docker compose \
    -f docker-compose.yml \
    -f compose.deploy.yml \
    ps

echo "Deployment completed: $API_IMAGE"
