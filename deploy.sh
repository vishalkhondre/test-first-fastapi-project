#!/bin/sh
set -eu
: "${RELEASE:?Set RELEASE to the image tag}"

stack() {
    docker compose -p flagpost-release -f compose.release.yaml "$@"
}

docker image inspect "flagpost:$RELEASE" --format '{{.Id}}'
stack up -d --wait db
stack run --rm --no-deps web alembic upgrade head
stack up -d --wait web
curl -fsS http://127.0.0.1:8011/health
echo
curl -fsS http://127.0.0.1:8011/flags
echo
