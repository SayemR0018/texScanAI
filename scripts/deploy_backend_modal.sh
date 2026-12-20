#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
bash scripts/export_models.sh
python -m scripts.verify_results
if [[ ! -f "$MODAL_CONFIG_PATH" && ( -z "${MODAL_TOKEN_ID:-}" || -z "${MODAL_TOKEN_SECRET:-}" ) ]]; then
  echo 'Missing Modal credentials. Run modal token new --verify after sourcing scripts/env.sh.' >&2
  exit 1
fi
modal deploy deploy/modal_app.py
