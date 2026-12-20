#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
python - "${1:-all}" <<'PY'
import shutil
import sys
from ml.common import MODELS, RESULTS, RUNS, read, sha

modules = ["fabric", "stitch"] if sys.argv[1] == "all" else [sys.argv[1]]
for module in modules:
    if module not in ("fabric", "stitch"):
        raise SystemExit("Expected fabric, stitch or all")
    info = read(MODELS / f"{module}_inference_config.json")
    report_path = RESULTS / f"{module}_test_report.json"
    report = read(report_path)
    graph = RUNS / report["run_id"] / "weights/best.onnx"
    target = MODELS / f"{module}.onnx"
    if report["onnx_sha256"] != info["sha256"]:
        raise ValueError("Metadata does not match evaluated graph")
    if not target.exists():
        if sha(graph) != info["sha256"]:
            raise ValueError("Refusing to stage unevaluated graph")
        shutil.copyfile(graph, target)
    if sha(target) != info["sha256"]:
        raise ValueError("Unexpected deployed graph")
    shutil.copyfile(report_path, MODELS / report_path.name)
    print(module, sha(target), target.stat().st_size, "bytes")
PY
