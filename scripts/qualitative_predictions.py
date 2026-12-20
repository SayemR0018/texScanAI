"""Record released-model predictions and ground truth for the committed sample images."""

import json
from pathlib import Path

from PIL import Image

from ml.common import MODELS, RESULTS, ROOT, log, provenance, register, save, sha
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

SAMPLES = ROOT / "frontend/public/samples"
FABRIC_DS = ROOT / "ml/datasets/bdfd9/BDFD9_v3"
STITCH_DS = ROOT / "ml/datasets/stitchingnet/StitchingNet"
FABRIC_NAMES = json.loads((ROOT / "docs/results/fabric_audit.json").read_text())[
    "names"
]
if isinstance(FABRIC_NAMES, dict):
    FABRIC_NAMES = [FABRIC_NAMES[k] for k in sorted(FABRIC_NAMES, key=int)]


def fabric_gt(filename):
    label = None
    for split in ("test", "train", "valid"):
        cand = FABRIC_DS / split / "labels" / (Path(filename).stem + ".txt")
        if cand.exists():
            label = cand
            break
    boxes = []
    if label is not None:
        for row in label.read_text().strip().splitlines():
            c, x, y, w, h = row.split()
            boxes.append(
                {
                    "class": FABRIC_NAMES[int(c)],
                    "box": [float(x), float(y), float(w), float(h)],
                }
            )
    return boxes


def stitch_gt(filename):
    for path in STITCH_DS.rglob(filename):
        parts = path.parts
        return "/".join(parts[parts.index("StitchingNet") + 1 : -1])
    return None


def run():
    meta = provenance("python -m scripts.qualitative_predictions")
    fabric = FabricDetector()
    stitch = StitchClassifier()
    out = {
        "meta": meta,
        "fabric_sha256": sha(MODELS / "fabric.onnx"),
        "stitch_sha256": sha(MODELS / "stitch.onnx"),
        "fabric": [],
        "stitch": [],
    }
    for path in sorted(SAMPLES.glob("BDFD9_*")):
        with Image.open(path) as image:
            result = fabric.predict(image)
        out["fabric"].append(
            {
                "file": path.name,
                "display_threshold": result["display_threshold"],
                "ground_truth": fabric_gt(path.name),
                "predictions": [
                    {
                        "class": d["class_name"],
                        "confidence": d["confidence"],
                        "box_xyxy_norm": d["bbox_xyxy_norm"],
                    }
                    for d in result["detections"]
                ],
            }
        )
    for path in sorted(SAMPLES.glob("[GK]_*.jpg")):
        with Image.open(path) as image:
            result = stitch.predict(image)
        out["stitch"].append(
            {
                "file": path.name,
                "ground_truth": stitch_gt(path.name),
                "predicted": result["predicted_class"],
                "top_k": result["top_k"],
                "is_uncertain": result["is_uncertain"],
                "defect_probability": result["binary"]["defect_probability"],
            }
        )
    dest = RESULTS / "qualitative_predictions.json"
    save(dest, out)
    register(meta, [dest])
    log(
        meta,
        "Recorded released-ONNX predictions and ground truth for committed sample images.",
    )
    print({k: len(v) for k, v in out.items() if isinstance(v, list)})


if __name__ == "__main__":
    run()
