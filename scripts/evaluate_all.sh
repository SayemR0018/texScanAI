#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
case "${1:-all}" in
  fabric) python -m ml.evaluation.evaluate_fabric ;;
  stitch) python -m ml.evaluation.evaluate_stitch ;;
  all) python -m ml.evaluation.evaluate_fabric; python -m ml.evaluation.evaluate_stitch ;;
  *) echo "Expected fabric, stitch or all" >&2; exit 2 ;;
esac
python -m scripts.verify_results
