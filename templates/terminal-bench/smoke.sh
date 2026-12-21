#!/bin/sh
set -eu

for tool in tb uv pytest; do
    test "$(command -v "$tool")" = "/opt/venv/bin/$tool"
done
tb --help >/dev/null
uv --version
pytest --version
docker --version
docker compose version
docker buildx version
