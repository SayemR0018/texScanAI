"""Record released-model predictions and ground truth for the committed sample images."""

import argparse
import shutil

from PIL import Image

from ml.audit_fabric import read_boxes
from ml.audit_stitch import samples
from ml.common import MODELS, RESULTS, ROOT, log, provenance, read, register, save, sha
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

SAMPLES = ROOT / "frontend/public/samples"
FABRIC_DS = ROOT / "ml/datasets/bdfd9/BDFD9_v3"
FABRIC_NAMES = read(RESULTS / "fabric_audit.json")["names"]
STITCH_NAMES = read(RESULTS / "stitch_audit.json")["classes"]
FABRIC_PHOTOS = [
    "BDFD9_0339.webp",
    "BDFD9_0658.jpg",
    "BDFD9_1047.jpg",
    "BDFD9_0724.jpg",
    "BDFD9_0200.webp",
    "BDFD9_0151.webp",
    "BDFD9_0008.webp",
    "BDFD9_0017.webp",
    "BDFD9_0971.jpg",
]
STITCH_PHOTOS = [
    "K_00_001.jpg",
    "G_03_001.jpg",
    "K_02_001.jpg",
    "G_01_001.jpg",
    "G_04_002.jpg",
    "G_05_001.jpg",
    "G_06_002.jpg",
    "G_07_003.jpg",
    "G_08_001.jpg",
    "G_09_001.jpg",
    "G_10_001.jpg",
]


def checked_copy(source, prepare):
    target = SAMPLES / source.name
    if not target.exists() and prepare:
        shutil.copyfile(source, target)
    if sha(source) != sha(target):
        raise ValueError(f"Sample differs from the test original: {target.name}")
    return target


def prepare_inputs(prepare):
    fabric, stitch = {}, {}
    for name in FABRIC_PHOTOS:
        source = FABRIC_DS / "test/images" / name
        path = checked_copy(source, prepare)
        boxes = read_boxes(
            FABRIC_DS / "test/labels" / f"{path.stem}.txt", len(FABRIC_NAMES)
        )
        if not boxes:
            raise ValueError(f"Expected a labeled sample: {path.name}")
        fabric[path] = [{"class": FABRIC_NAMES[c], "box": xywh} for c, *xywh in boxes]
    by_name = {p.name: (p, k) for p, k in samples("test")}
    for name in STITCH_PHOTOS:
        source, k = by_name[name]
        stitch[checked_copy(source, prepare)] = (
            "/".join(source.parts[-3:-1]),
            STITCH_NAMES[k],
        )
    if set(SAMPLES.iterdir()) != set(fabric) | set(stitch):
        raise ValueError("Unexpected file in the public sample directory")
    if {b["class"] for boxes in fabric.values() for b in boxes} != set(FABRIC_NAMES):
        raise ValueError("Missing surface class")
    if {label for _, label in stitch.values()} != set(STITCH_NAMES):
        raise ValueError("Missing stitch class")
    return fabric, stitch


def run(prepare, record):
    dest = RESULTS / "qualitative_predictions.json"
    public = ROOT / "frontend/src/samples.json"
    if record and (dest.exists() or public.exists()):
        raise FileExistsError("Gallery already published. Omit --record to verify it.")
    photos, crops = prepare_inputs(prepare)
    if not record:
        print(
            "Verified held-out sample bytes and complete label coverage",
            len(photos),
            len(crops),
        )
        return
    meta = provenance(
        "python -m scripts.qualitative_predictions --record"
        + (" --prepare" if prepare else "")
    )
    fabric = FabricDetector()
    stitch = StitchClassifier()
    out = {
        "meta": meta,
        "fabric_sha256": sha(MODELS / "fabric.onnx"),
        "stitch_sha256": sha(MODELS / "stitch.onnx"),
        "fabric": [],
        "stitch": [],
    }
    index = {"fabric": [], "stitch": [], "colors": fabric.info["colors"]}
    for path, boxes in photos.items():
        index["fabric"].append(
            {
                "file": path.name,
                "label": ", ".join(dict.fromkeys(b["class"] for b in boxes)),
            }
        )
        with Image.open(path) as image:
            result = fabric.predict(image)
        out["fabric"].append(
            {
                "file": path.name,
                "sha256": sha(path),
                "display_threshold": result["display_threshold"],
                "ground_truth": boxes,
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
    for path, (truth, label) in crops.items():
        index["stitch"].append({"file": path.name, "label": label})
        with Image.open(path) as image:
            result = stitch.predict(image)
        out["stitch"].append(
            {
                "file": path.name,
                "sha256": sha(path),
                "ground_truth": truth,
                "class": label,
                "predicted": result["predicted_class"],
                "top_k": result["top_k"],
                "is_uncertain": result["is_uncertain"],
                "defect_probability": result["binary"]["defect_probability"],
            }
        )
    save(dest, out)
    save(public, index)
    register(meta, [dest, public, *photos, *crops])
    log(
        meta,
        "Recorded released-ONNX predictions and ground truth for committed sample images.",
    )
    print({k: len(v) for k, v in out.items() if isinstance(v, list)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepare", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    run(args.prepare, args.record)
