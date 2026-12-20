"""CPU inference primitives shared between candidate profiling and serving."""

from importlib import import_module
from pathlib import Path
from time import perf_counter

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps

from ml.common import MODELS, RUNS, read, sha


def cpu_session(path):
    options = ort.SessionOptions()
    options.intra_op_num_threads = 1
    options.inter_op_num_threads = 1
    options.execution_mode = ort.ExecutionMode.ORT_SEQUENTIAL
    return ort.InferenceSession(
        str(path), sess_options=options, providers=["CPUExecutionProvider"]
    )


def prepare_image(image, max_side):
    rgb = ImageOps.exif_transpose(image).convert("RGB")
    original = rgb.size
    if max(original) > max_side:
        rgb.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
    return rgb, original


def letterbox(image, side, max_side=4096):
    rgb, original = prepare_image(image, max_side)
    ratio = side / max(rgb.size)
    size = tuple(max(1, round(d * ratio)) for d in rgb.size)
    offset = tuple((side - d) // 2 for d in size)
    canvas = Image.new("RGB", (side, side), (114, 114, 114))
    canvas.paste(rgb.resize(size, Image.Resampling.BILINEAR), offset)
    tensor = np.asarray(canvas, dtype=np.float32).transpose(2, 0, 1)[None] / 255.0
    return np.ascontiguousarray(tensor), (original, size, offset)


def boxes_from_rows(rows, transform, names, threshold):
    original, size, offset = transform
    if rows.ndim != 3 or rows.shape[0] != 1 or rows.shape[2] != 6:
        raise ValueError(f"Expected YOLO26 NMS-free [1, K, 6], received {rows.shape}")
    if not np.isfinite(rows).all():
        raise ValueError("Non-finite detector output")
    selected = rows[0, rows[0, :, 4] >= threshold]
    # Undo the integer padding and rounded resize, not an approximate scalar gain.
    norm = np.clip((selected[:, :4] - offset * 2) / (size * 2), 0, 1)
    pixels = norm * (original * 2)
    detections = []
    for row, box, px in zip(selected, norm, pixels, strict=True):
        if box[0] >= box[2] or box[1] >= box[3]:
            continue
        cls = int(row[5])
        if not (0 <= cls < len(names) and cls == row[5] and 0 <= row[4] <= 1):
            raise ValueError("Invalid detector prediction")
        detections.append(
            {
                "class_id": cls,
                "class_name": names[cls],
                "confidence": float(row[4]),
                "bbox_xyxy_px": px.tolist(),
                "bbox_xyxy_norm": box.tolist(),
            }
        )
    return detections


def timed_forward(session, tensor):
    name = session.get_inputs()[0].name
    start = perf_counter()
    output = session.run(None, {name: tensor})[0]
    return output, (perf_counter() - start) * 1000


class FabricDetector:
    def __init__(
        self, model_dir=MODELS, backend="onnx", max_side=4096, conf_floor=None
    ):
        directory = Path(model_dir)
        self.info = read(directory / "fabric_inference_config.json")
        self.max_side = max_side
        self.backend = backend
        self.floor = self.info["conf_floor"] if conf_floor is None else conf_floor
        if not 0 < self.floor <= self.info["threshold"]:
            raise ValueError(
                "Confidence floor must be positive and no higher than the display threshold"
            )
        if backend == "onnx":
            graph = directory / "fabric.onnx"
            if sha(graph) != self.info["sha256"]:
                raise ValueError("Detector digest mismatch")
            self.session = cpu_session(graph)
            if self.session.get_inputs()[0].shape != [
                1,
                3,
                self.info["input_size"],
                self.info["input_size"],
            ]:
                raise ValueError("Inconsistent detector input size")
        elif backend == "torch":
            path = RUNS / self.info["version"] / "weights/best.pt"
            if sha(path) != self.info["training"]["checkpoint_sha256"]:
                raise ValueError("Checkpoint digest mismatch")
            self.forward = import_module("ml.training.reference").fabric_forward(
                path, self.info["settings"]["max_det"]
            )
        else:
            raise ValueError("Unknown inference backend")

    def predict(self, image: Image.Image, conf=None) -> dict:
        threshold = self.floor if conf is None else conf
        if not self.floor <= threshold <= 1:
            raise ValueError("Confidence outside supported range")
        tensor, transform = letterbox(image, self.info["input_size"], self.max_side)
        if self.backend == "onnx":
            rows, elapsed = timed_forward(self.session, tensor)
        else:
            start = perf_counter()
            rows = self.forward(tensor)
            elapsed = (perf_counter() - start) * 1000
        width, height = transform[0]
        return {
            "model": {
                "name": self.info["name"],
                "version": self.info["version"],
                "sha256_short": self.info["sha256"][:12],
            },
            "image": {"width": width, "height": height},
            "inference_ms": elapsed,
            "conf_floor": threshold,
            "display_threshold": max(threshold, self.info["threshold"]),
            "detections": boxes_from_rows(
                rows, transform, self.info["classes"], threshold
            ),
            "notes": ["Fabric surface only. No detection does not rule out a defect."],
        }
