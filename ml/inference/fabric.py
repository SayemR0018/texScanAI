"""CPU inference primitives shared between candidate profiling and serving."""

from time import perf_counter

import numpy as np
import onnxruntime as ort
from PIL import Image, ImageOps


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
