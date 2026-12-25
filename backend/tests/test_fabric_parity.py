"""Compare decoded detections one-to-one, allowing different TopK tie ordering."""

import numpy as np
from PIL import Image
from scipy.optimize import linear_sum_assignment

from ml.common import FABRIC, MODELS, RESULTS, read, sha
from ml.evaluation.detection import iou_matrix
from ml.inference.fabric import boxes_from_rows, cpu_session, letterbox, timed_forward
from ml.training.compare_fabric import checkpoint
from ml.training.reference import fabric_forward


def assert_boxes(actual, reference, name):
    assert len(actual) == len(reference), (name, len(actual), len(reference))
    if not actual:
        return
    overlap = iou_matrix(
        [d["bbox_xyxy_norm"] for d in actual],
        [d["bbox_xyxy_norm"] for d in reference],
    )
    same_class = np.equal.outer(
        [d["class_id"] for d in actual], [d["class_id"] for d in reference]
    )
    delta = np.abs(
        np.subtract.outer(
            [d["confidence"] for d in actual], [d["confidence"] for d in reference]
        )
    )
    allowed = same_class & (overlap > 0.9) & (delta < 0.02)
    pairs = linear_sum_assignment(~allowed)
    assert allowed[pairs].all(), (name, overlap, delta, same_class)


def test_fabric_parity():
    run = read(RESULTS / "fabric_selection.json")["selected"]
    graph = MODELS / "fabric.onnx"
    assert sha(graph) == read(RESULTS / "fabric_operating_point.json")["onnx_sha256"]
    check_split(run, graph, "test")


def check_split(run, graph, split):
    session = cpu_session(graph)
    side = session.get_inputs()[0].shape[-1]
    forward = fabric_forward(checkpoint(run), session.get_outputs()[0].shape[1])
    names = read(RESULTS / "fabric_audit.json")["names"]
    paths = sorted(
        p
        for p in (FABRIC / "BDFD9_v3" / split / "images").iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".webp", ".png"}
    )
    paths = np.random.default_rng(0).choice(paths, 30, replace=False)
    count = 0
    cutoff = (
        0.25
        if run["benchmark"]
        else read(RESULTS / "fabric_operating_point.json")["threshold"]
    )
    for path in paths:
        with Image.open(path) as image:
            tensor, transform = letterbox(image, side)
        rows, _ = timed_forward(session, tensor)
        actual = boxes_from_rows(rows, transform, names, cutoff)
        reference = boxes_from_rows(forward(tensor), transform, names, cutoff)
        assert_boxes(actual, reference, path.name)
        count += len(reference)
    assert count > 0, "No matched detections; cannot establish non-empty parity"
    print(f"Fabric: {len(paths)} {split} images, {count} matched detections")
    return {"samples": len(paths), "matched": count, "cutoff": cutoff}


if __name__ == "__main__":
    # A separate engineering check; pytest always requires the selected model.
    benchmark = read(RESULTS / "fabric-E1-seed0-benchmark/run.json")
    check_split(benchmark, checkpoint(benchmark).with_suffix(".onnx"), "valid")
