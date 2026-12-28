#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
mkdir -p "$ROOT/wheels"
docker run --rm \
  -v "$ROOT/wheels:/wheels" \
  -v "$ROOT/requirements.txt:/requirements.txt:ro" \
  python:3.12-slim \
  pip download --default-timeout=180 --retries 10 -d /wheels -r /requirements.txt
echo "Wheels saved to $ROOT/wheels"
