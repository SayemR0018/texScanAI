#!/usr/bin/env bash
# Run the seed-zero validation candidates serially on the laptop GPU.
set -euo pipefail
source "$(dirname "$0")/env.sh"
candidate() {
  local id="$1" batch="$2"
  local name="fabric-$id-seed0"
  if [[ -f "docs/results/$name/run.json" && -f "ml/runs/$name/weights/best.pt" ]]; then
    echo "Already completed: $name"
    return
  fi
  python -u -m ml.training.train_fabric --experiment "$id" --batch "$batch" > ".cache/$id.log" 2>&1
}
candidate E1 8
candidate E2 8
candidate E3 3
echo "Review validation artifacts before python -m ml.training.train_fabric --freeze"
