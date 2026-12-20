"""StitchingNet RGB preprocessing and EfficientNet-B0 predictions."""

from importlib import import_module
from pathlib import Path
from time import perf_counter

import numpy as np
from PIL import Image

from ml.common import MODELS, RUNS, read, sha
from ml.inference.fabric import cpu_session, prepare_image, timed_forward


def preprocess(image, settings, max_side=4096):
    rgb, original = prepare_image(image, max_side)
    side = settings["input_size"]
    resized = rgb.resize((side, side), Image.Resampling.BILINEAR)
    mean, std = np.array(settings["normalization"], dtype=np.float32)
    x = (np.asarray(resized, dtype=np.float32) / 255.0 - mean) / std
    return np.ascontiguousarray(x.transpose(2, 0, 1)[None]), original


def softmax(logits):
    x = np.asarray(logits[0], dtype=np.float64)
    if not np.isfinite(x).all():
        raise ValueError("Non-finite classifier scores")
    scores = np.exp(x - x.max())
    return scores / scores.sum()


class StitchClassifier:
    def __init__(self, model_dir=MODELS, backend="onnx", max_side=4096):
        directory = Path(model_dir)
        self.info = read(directory / "stitch_inference_config.json")
        self.backend = backend
        self.max_side = max_side
        if backend == "onnx":
            graph = directory / "stitch.onnx"
            if sha(graph) != self.info["sha256"]:
                raise ValueError("Stitch graph digest mismatch")
            self.session = cpu_session(graph)
            if self.session.get_outputs()[0].shape != [1, len(self.info["classes"])]:
                raise ValueError("Stitch class count mismatch")
        elif backend == "torch":
            path = RUNS / self.info["version"] / "weights/best.pt"
            self.forward = import_module("ml.training.reference").stitch_forward(
                path, self.info["training"]
            )
        else:
            raise ValueError("Unknown inference backend")

    def predict(self, image: Image.Image) -> dict:
        batch, (width, height) = preprocess(image, self.info["training"], self.max_side)
        if self.backend == "onnx":
            logits, ms = timed_forward(self.session, batch)
        else:
            start = perf_counter()
            logits = self.forward(batch)
            ms = (perf_counter() - start) * 1000
        probs = softmax(logits)
        names = self.info["classes"]
        order = np.argsort(-probs, kind="stable")
        return {
            "model": {
                "name": self.info["name"],
                "version": self.info["version"],
                "sha256_short": self.info["sha256"][:12],
            },
            "image": {"width": width, "height": height},
            "inference_ms": ms,
            "top_k": [
                {"class_name": names[i], "probability": float(probs[i])}
                for i in order[:3]
            ],
            "predicted_class": names[order[0]],
            "is_uncertain": bool(probs.max() < self.info["threshold"]),
            "binary": {"defect_probability": float(1 - probs[names.index("Normal")])},
            "notes": [
                "Only for close-up sewing-stitch crops. Review any uncertain result manually."
            ],
        }
