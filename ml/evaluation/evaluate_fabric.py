"""Score the frozen export exactly once, retaining image-level cache for analysis."""

import csv
import time

import numpy as np
import yaml

from ml.common import (
    FABRIC,
    MODELS,
    RESULTS,
    RUNS,
    log,
    provenance,
    read,
    register,
    require_pretest_commit,
    save,
    sha,
)
from ml.evaluation.error_analysis import analyze
from ml.evaluation.figures import PALETTE, fabric_figures
from ml.training.compare_fabric import checkpoint
from ml.training.validate_fabric import AP_FLOOR, detector_records


def evaluate():
    dest = RESULTS / "fabric_test_report.json"
    if dest.exists():
        print("Already evaluated. Reading saved report only:", dest)
        return
    require_pretest_commit(
        RESULTS / "fabric_selection.json", RESULTS / "fabric_operating_point.json"
    )
    run = provenance("bash scripts/evaluate_all.sh fabric")
    start = time.perf_counter()
    selected = read(RESULTS / "fabric_selection.json")["selected"]
    name = selected["run_id"]
    (profile,) = [
        p
        for p in read(RESULTS / "fabric_comparison.json")["candidates"]
        if p["run_id"] == name
    ]
    point = read(RESULTS / "fabric_operating_point.json")
    graph = checkpoint(selected).with_suffix(".onnx")
    if (
        point["run_id"] != name
        or point["split"] != "valid"
        or point["ap_floor"] != AP_FLOOR
        or not sha(graph) == point["onnx_sha256"] == profile["onnx_sha256"]
    ):
        raise ValueError("Graph or threshold differs from frozen validation artifacts")
    audit = read(RESULTS / "fabric_audit.json")
    assert read(FABRIC / ".source.json") == audit["source"]
    names = audit["names"]
    config = yaml.safe_load((RESULTS / name / "args.yaml").read_text())
    cache = RUNS / name / "test_predictions"
    records = detector_records(graph, names, FABRIC / "BDFD9_v3/test/images", cache)
    assert len(records) == audit["split"]["test"] and len(records) >= 100
    assert sum(len(r["targets"]) for r in records) == sum(
        audit["instances_by_class"]["test"].values()
    )
    latency = [r["inference_ms"] for r in records]
    threshold = point["threshold"]
    report = {
        **run,
        "run_id": name,
        "split": "test",
        "threshold": threshold,
        "conf_floor": point["conf_floor"],
        "ap_floor": AP_FLOOR,
        "onnx_sha256": sha(graph),
        "selection_sha256": sha(RESULTS / "fabric_selection.json"),
        "operating_point_sha256": sha(RESULTS / "fabric_operating_point.json"),
        "parameters": profile["parameters_before_export"],
        "model_bytes": graph.stat().st_size,
        "latency": {
            "method": "ONNX Runtime CPU forward only, all test images, batch 1",
            "threads": 1,
            "count": len(records),
            "median_ms": float(np.median(latency)),
            "p95_ms": float(np.percentile(latency, 95)),
        },
        **analyze(records, names, threshold),
    }
    artifacts = fabric_figures(records, report, "test", RESULTS)
    with (RESULTS / name / "results.csv").open() as f:
        history = [{k: float(v) for k, v in row.items()} for row in csv.DictReader(f)]
    keys = (
        "imgsz",
        "batch",
        "epochs",
        "patience",
        "deterministic",
        "optimizer",
        "seed",
        "amp",
        "degrees",
        "fliplr",
        "flipud",
        "mosaic",
        "close_mosaic",
        "scale",
        "translate",
        "hsv_h",
        "hsv_s",
        "hsv_v",
        "nms",
        "max_det",
    )
    metadata = {
        "name": "YOLO26" + config["model"].split("yolo26")[-1].split(".")[0],
        "version": name,
        "sha256": sha(graph),
        "training_commit": selected["commit"],
        "input_size": profile["side"],
        "classes": names,
        "colors": PALETTE[: len(names)],
        "threshold": threshold,
        "conf_floor": point["conf_floor"],
        "dataset": {
            "name": "BDFD9 v3",
            "doi": "10.17632/z49cc7zvfc.3",
            "license": "CC BY 4.0",
            "split": audit["split"],
        },
        "pretrained": "COCO",
        "training": selected,
        "settings": {k: config[k] for k in keys},
        "history": history,
    }
    config_path = MODELS / "fabric_inference_config.json"
    save(config_path, metadata)
    save(dest, report)
    register(run, [*artifacts, dest, config_path])
    log(
        run,
        f"Frozen fabric test: mAP50 {report['map50']:.5f}, mAP50-95 {report['map50_95']:.5f}, "
        f"F1 {report['f1']:.5f}. Scoring and plotting {time.perf_counter() - start:.1f} s. "
        "[Report](results/fabric_test_report.json).",
    )
    print(
        {
            key: report[key]
            for key in ("map50", "map50_95", "precision", "recall", "f1", "latency")
        }
    )


if __name__ == "__main__":
    evaluate()
