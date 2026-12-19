"""Lock the UI operating point from validation data, never from test predictions."""

import argparse
import json
from pathlib import Path

from PIL import Image

from ml.audit_fabric import read_boxes
from ml.common import FABRIC, RESULTS, RUNS, log, provenance, read, register, save, sha
from ml.evaluation.detection import choose_threshold, rankings
from ml.evaluation.prediction_cache import predict_once
from ml.inference.fabric import boxes_from_rows, cpu_session, letterbox, timed_forward
from ml.training.compare_fabric import checkpoint

AP_FLOOR = 0.001


def ground_truth(path, nc):
    boxes = read_boxes(path.parents[1] / "labels" / f"{path.stem}.txt", nc)
    return [
        {
            "class_id": c,
            "box": [x - w / 2, y - h / 2, x + w / 2, y + h / 2],
            "area": w * h,
        }
        for c, x, y, w, h in boxes
    ]


def detector_records(graph: Path, names, images, cache):
    session = cpu_session(graph)
    side = session.get_inputs()[0].shape[-1]
    paths = sorted(
        p
        for p in images.iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )

    def infer(path):
        with Image.open(path) as im:
            batch, transform = letterbox(im, side)
        rows, latency = timed_forward(session, batch)
        return {
            "inference_ms": latency,
            "detections": boxes_from_rows(rows, transform, names, AP_FLOOR),
        }

    identity = {
        "onnx_sha256": sha(graph),
        "side": side,
        "names": names,
        "split": images.parent.name,
        "ap_floor": AP_FLOOR,
        "preprocessing": sha(Path(__file__).parents[1] / "inference/fabric.py"),
    }
    records = predict_once(cache, identity, paths, infer)
    for record, path in zip(records, paths, strict=True):
        record["targets"] = ground_truth(path, len(names))
    return records


def validate(benchmark):
    audit = read(RESULTS / "fabric_audit.json")
    names = audit["names"]
    if benchmark:
        run = read(RESULTS / "fabric-E1-seed0-benchmark/run.json")
    else:
        run = read(RESULTS / "fabric_selection.json")["selected"]
    graph = checkpoint(run).with_suffix(".onnx")
    if not benchmark:
        profiles = read(RESULTS / "fabric_comparison.json")["candidates"]
        (profile,) = [p for p in profiles if p["run_id"] == run["run_id"]]
        assert sha(graph) == profile["onnx_sha256"]
    records = detector_records(
        graph,
        names,
        FABRIC / "BDFD9_v3/valid/images",
        RUNS / run["run_id"] / "validation_predictions" / sha(graph)[:16],
    )
    assert len(records) == audit["split"]["valid"]
    all_classes, per_class = rankings(records, len(names))
    decision = choose_threshold(all_classes)
    print(json.dumps({k: v for k, v in decision.items() if k != "sweep"}))
    print(
        "Validation AP50 by class:", [round(float(r.ap()[0][0]), 4) for r in per_class]
    )
    if benchmark:
        return
    target = RESULTS / "fabric_operating_point.json"
    if target.exists():
        raise FileExistsError(target)
    source = provenance("python -m ml.training.validate_fabric")
    save(RUNS / run["run_id"] / "validation.json", records)
    save(
        target,
        {
            **source,
            **decision,
            "run_id": run["run_id"],
            "split": "valid",
            "onnx_sha256": sha(graph),
            "ap_floor": AP_FLOOR,
        },
    )
    register(source, [target])
    log(
        source,
        f"Frozen validation micro-F1 threshold {decision['threshold']}, "
        f"floor {decision['conf_floor']}. IoU 0.5, class-aware, ties favor the higher threshold.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-benchmark", action="store_true")
    validate(parser.parse_args().check_benchmark)
