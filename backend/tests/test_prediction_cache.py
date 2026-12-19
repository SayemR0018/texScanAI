from pathlib import Path

import pytest
from PIL import Image

from ml.common import FABRIC, MODELS, RESULTS, RUNS, read, sha
from ml.evaluation.prediction_cache import predict_once
from ml.inference.fabric import boxes_from_rows, cpu_session, letterbox, timed_forward


def test_resume_preserves_real_inference_and_rejects_input_change(tmp_path: Path):
    graph = MODELS / "fabric.onnx"
    if not graph.exists():
        graph = RUNS / "fabric-E1-seed0/weights/best.onnx"
    session = cpu_session(graph)
    names = read(RESULTS / "fabric_audit.json")["names"]
    side = session.get_inputs()[0].shape[-1]
    paths = sorted((FABRIC / "BDFD9_v3/valid/images").glob("*.webp"))[:2]
    assert len(paths) == 2
    completed = []

    def predict(path):
        if path == paths[1] and len(completed) == 1:
            completed.append(None)
            raise InterruptedError
        with Image.open(path) as im:
            tensor, transform = letterbox(im, side)
        rows, latency = timed_forward(session, tensor)
        completed.append(path)
        return {
            "detections": boxes_from_rows(rows, transform, names, 0.1),
            "ms": latency,
        }

    details = {"run": sha(graph), "split": "valid"}
    with pytest.raises(InterruptedError):
        predict_once(tmp_path, details, paths, predict)
    data = predict_once(tmp_path, details, paths, predict)
    assert completed == [paths[0], None, paths[1]]
    assert data == predict_once(tmp_path, details, paths, predict)
    assert len(completed) == 3
    with pytest.raises(ValueError):
        predict_once(tmp_path, details, reversed(paths), predict)
    with pytest.raises(ValueError):
        predict_once(tmp_path, {**details, "run": "fabric-E2-seed0"}, paths, predict)
