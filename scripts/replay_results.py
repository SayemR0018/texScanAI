"""Reporting only. Never writes to the training caches or changes a decision.

Use --predict once per audit (fresh CPU inference); --score can be repeated
without another forward pass. --record publishes an additional audit report.
"""

import argparse
from importlib.metadata import version
from pathlib import Path

import numpy as np
from pycocotools.coco import COCO
from pycocotools.cocoeval import COCOeval
from scipy.stats import rankdata
from sklearn.metrics import classification_report, confusion_matrix, roc_curve

from ml.audit_stitch import SPLITS, samples
from ml.common import (
    FABRIC,
    MODELS,
    RESULTS,
    ROOT,
    RUNS,
    provenance,
    read,
    register,
    save,
    sha,
)
from ml.evaluation.detection import choose_threshold, rankings
from ml.evaluation.error_analysis import analyze
from ml.evaluation.evaluate_stitch import bootstrap, infer
from ml.training.validate_fabric import AP_FLOOR, detector_records, ground_truth


def release(module):
    report = read(RESULTS / f"{module}_test_report.json")
    point = read(RESULTS / f"{module}_operating_point.json")
    graph = MODELS / f"{module}.onnx"
    assert sha(graph) == report["onnx_sha256"] == point["onnx_sha256"]
    assert report["split"] == "test" and report["threshold"] == point["threshold"]
    return graph, point, report


def images(split):
    return FABRIC / "BDFD9_v3" / split / "images"


def predict(root):
    graph, _, report = release("fabric")
    stitch, _, classifier = release("stitch")
    root.mkdir(parents=True, exist_ok=False)
    meta = provenance(f"python -m scripts.replay_results --predict --id {root.name}")
    rows = detector_records(
        graph, list(report["per_class"]), images("test"), root / "fabric"
    )
    assert len(rows) == report["images"]
    print(f"Fresh detector: {len(rows)} test images", flush=True)
    targets, _, _ = infer(
        "test",
        read(RESULTS / classifier["run_id"] / "run.json"),
        stitch,
        cache=root / "stitch",
    )
    assert len(targets) == classifier["images"]
    print(f"Fresh classifier: {len(targets)} test crops", flush=True)
    save(root / "complete.json", meta)


def records(cache, paths, identity):
    manifest = read(cache / "inputs.json")
    for k, v in identity.items():
        assert manifest["identity"][k] == v, (cache, k)
    result = []
    for i, (file, path) in enumerate(zip(manifest["files"], paths, strict=True)):
        assert file == {"name": path.name, "sha256": sha(path)}
        row = read(cache / f"{i:05d}.json")
        assert row["filename"] == path.name
        result.append(row)
    return result


def detector_cache(cache, split, report):
    names = list(report["per_class"])
    paths = sorted(
        p
        for p in images(split).iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
    )
    rows = records(
        cache,
        paths,
        {
            "split": split,
            "names": names,
            "ap_floor": AP_FLOOR,
            "onnx_sha256": report["onnx_sha256"],
        },
    )
    for row, path in zip(rows, paths, strict=True):
        row["targets"] = ground_truth(path, len(names))
    return rows


def classifier_cache(cache, split, report):
    pairs = samples(split)
    config = read(RESULTS / report["run_id"] / "run.json")
    rows = records(
        cache,
        [p for p, _ in pairs],
        {
            "split": split,
            "sha256": report["onnx_sha256"],
            "split_sha256": sha(SPLITS),
            "normalization": config["normalization"],
        },
    )
    probs = np.array([r["probs"] for r in rows])
    assert probs.shape == (len(pairs), len(report["per_class"]))
    assert np.all(probs >= 0)
    close(probs.sum(axis=1), 1)
    return np.array([k for _, k in pairs]), probs


def close(a, b):
    np.testing.assert_allclose(a, b, rtol=0, atol=1e-12, equal_nan=False)


def validation():
    # Reproduce the already archived decisions from the original VALIDATION
    # caches; no new choice, no use of any test record. All inputs hash checked.
    graph, point, report = release("fabric")
    cache = RUNS / report["run_id"] / "validation_predictions" / sha(graph)[:16]
    rows = detector_cache(cache, "valid", report)
    ranking, _ = rankings(rows, len(report["per_class"]))
    for key, value in choose_threshold(ranking).items():
        assert value == point[key], key
    print(
        "Validation detector:",
        len(rows),
        "images, all",
        len(point["sweep"]),
        "grid points match. Locked threshold",
        point["threshold"],
    )
    _, point, report = release("stitch")
    y, p = classifier_cache(
        RUNS / report["run_id"] / "valid_predictions", "valid", report
    )
    conf = p.max(axis=1)
    close(np.quantile(conf, 0.20), point["threshold"])
    keep = conf >= point["threshold"]
    close(keep.mean(), point["coverage"])
    close((p.argmax(1)[keep] == y[keep]).mean(), point["accuracy_when_retained"])
    print(
        "Validation stitch:",
        len(y),
        "crops; locked 20th percentile",
        point["threshold"],
    )


def xywh(box):
    # A common 1000 x 1000 coordinate system preserves IoU within every image.
    x, y, r, b = np.asarray(box) * 1000
    return [x, y, r - x, b - y]


def coco_ap(rows, names):
    gt = COCO()
    truth, pred = [], []
    for idx, row in enumerate(rows):
        for target in row["targets"]:
            box = xywh(target["box"])
            truth.append(
                {
                    "id": len(truth) + 1,
                    "image_id": idx,
                    "category_id": target["class_id"],
                    "bbox": box,
                    "area": box[2] * box[3],
                    "iscrowd": 0,
                }
            )
        for detection in row["detections"]:
            pred.append(
                {
                    "image_id": idx,
                    "category_id": detection["class_id"],
                    "bbox": xywh(detection["bbox_xyxy_norm"]),
                    "score": detection["confidence"],
                }
            )
    gt.dataset = {
        "images": [{"id": i} for i in range(len(rows))],
        "annotations": truth,
        "categories": [{"id": i, "name": s} for i, s in enumerate(names)],
    }
    gt.createIndex()
    evaluator = COCOeval(gt, gt.loadRes(pred), "bbox")
    evaluator.params.maxDets = [1, 10, 300]
    evaluator.evaluate()
    evaluator.accumulate()
    pr = evaluator.eval["precision"][:, :, :, 0, -1]
    assert pr.shape == (10, 101, len(names)) and (pr >= 0).all()
    return pr[0].mean(0), pr.mean((0, 1))


def overlap(a, b):
    x, y, w, h = xywh(a)
    lft, top, width, height = xywh(b)
    dx = max(0, min(x + w, lft + width) - max(x, lft))
    dy = max(0, min(y + h, top + height) - max(y, top))
    return dx * dy / (w * h + width * height - dx * dy)


def box_matrix(rows, n, cutoff):
    cm = np.zeros((n + 1, n + 1), dtype=int)
    for row in rows:
        remaining = list(row["targets"])
        pending = sorted(
            (d for d in row["detections"] if d["confidence"] >= cutoff),
            key=lambda d: -d["confidence"],
        )
        for same_class in (True, False):
            extras = []
            for det in pending:
                k = det["class_id"]
                candidates = [
                    (i, overlap(t["box"], det["bbox_xyxy_norm"]))
                    for i, t in enumerate(remaining)
                    if not same_class or t["class_id"] == k
                ]
                j, iou = max(candidates, key=lambda pair: pair[1], default=(-1, 0))
                if iou >= 0.5:
                    cm[remaining.pop(j)["class_id"], k] += 1
                else:
                    extras.append(det)
            pending = extras
        for det in pending:
            cm[n, det["class_id"]] += 1
        for t in remaining:
            cm[t["class_id"], n] += 1
    return cm


def scores(cm):
    tp = cm.diagonal()
    pred, actual = cm.sum(0), cm.sum(1)
    return np.array(
        [
            tp / np.maximum(1, pred),
            tp / np.maximum(1, actual),
            2 * tp / np.maximum(1, actual + pred),
        ]
    )


def detector_score(root):
    _, _, report = release("fabric")
    names = list(report["per_class"])
    rows = detector_cache(root / "fabric", "test", report)
    computed = analyze(rows, names, report["threshold"])
    for field, actual in computed.items():
        assert actual == report[field], field
    assert report["ci"]["resamples"] >= 1000 and report["ci"]["seed"] == 0
    ap, ap_all = coco_ap(rows, names)
    cm = box_matrix(rows, len(names), report["threshold"])
    np.testing.assert_array_equal(cm, report["confusion"]["counts"])
    stats = scores(cm)[:, :-1]
    for i, row in enumerate(report["per_class"].values()):
        close(
            [ap[i], ap_all[i], *stats[:, i]],
            [row[k] for k in ("ap50", "ap50_95", "precision", "recall", "f1")],
        )
    tp, pred, actual = cm.trace(), cm[:, :-1].sum(), cm[:-1].sum()
    close(
        [ap.mean(), ap_all.mean(), tp / pred, tp / actual, 2 * tp / (pred + actual)],
        [report[k] for k in ("map50", "map50_95", "precision", "recall", "f1")],
    )
    print(
        "COCOeval & project match: AP50, AP50:95",
        ap.mean(),
        ap_all.mean(),
        "TP FP FN",
        tp,
        pred - tp,
        actual - tp,
        "macro P/R/F1",
        stats.mean(1),
    )
    return {
        "images": len(rows),
        "onnx_sha256": report["onnx_sha256"],
        "coco_ap50": ap.tolist(),
        "coco_ap50_95": ap_all.tolist(),
        "macro_precision_recall_f1": stats.mean(1).tolist(),
    }


def resample(y, pred, n):
    rng = np.random.default_rng(0)
    out = []
    for _ in range(1000):
        take = rng.choice(len(y), size=len(y), replace=True)
        cm = np.zeros((n, n), dtype=int)
        np.add.at(cm, (y[take], pred[take]), 1)
        f1 = scores(cm)[2]
        out.append([cm.trace() / len(y), f1.mean(), *f1])
    return np.quantile(out, [0.025, 0.975], axis=0).T


def stitch_score(root):
    _, _, report = release("stitch")
    names = read(SPLITS)["classes"]
    n = len(names)
    assert names == list(report["per_class"]) and names[0] == "Normal"
    y, p = classifier_cache(root / "stitch", "test", report)
    pred, conf = p.argmax(1), p.max(1)
    cm = np.zeros((n, n), dtype=int)
    np.add.at(cm, (y, pred), 1)
    np.testing.assert_array_equal(cm, confusion_matrix(y, pred))
    np.testing.assert_array_equal(cm, report["confusion"]["counts"])
    close(cm / cm.sum(1, keepdims=True), report["confusion"]["normalized"])
    ref = classification_report(
        y, pred, target_names=names, output_dict=True, zero_division=0
    )
    stats = scores(cm)
    for i, name in enumerate(names):
        s = report["per_class"][name]
        assert ref[name] == s
        close(stats[:, i], [s["precision"], s["recall"], s["f1-score"]])
    close(
        [cm.trace() / len(y), stats[2].mean()], [report["accuracy"], report["macro_f1"]]
    )
    keep = conf >= report["threshold"]
    close(
        [keep.mean(), (pred[keep] == y[keep]).mean()],
        [report["coverage"], report["retained_accuracy"]],
    )
    b = report["binary"]
    defect, positive = 1 - p[:, 0], y != 0
    pos = int(positive.sum())
    auc = (rankdata(defect)[positive].sum() - pos * (pos + 1) / 2) / (
        pos * (len(y) - pos)
    )
    close(auc, b["auroc"])
    assert b["threshold"] == 0.5
    binary = confusion_matrix(positive, defect >= b["threshold"])
    close(scores(binary)[:, 1], [b["precision"], b["recall"], b["f1-score"]])
    fpr, tpr, _ = roc_curve(positive, defect)
    close(fpr, report["roc"]["fpr"])
    close(tpr, report["roc"]["tpr"])
    bins = np.digitize(conf, np.arange(1, 15) / 15)
    close(
        np.abs(np.bincount(bins, weights=conf - (pred == y))).sum() / len(y),
        report["ece"],
    )
    ci = resample(y, pred, n)
    assert bootstrap(y, pred, n) == report["ci"]
    close(ci[:2], [report["ci"]["accuracy"], report["ci"]["macro_f1"]])
    baseline = report["majority_baseline"]
    most = np.argmax(read(RESULTS / "stitch_audit.json")["split_counts"]["train"])
    assert names[most] == baseline["class"]
    acc = (y == most).mean()
    close([acc, 2 * acc / (1 + acc) / n], [baseline["accuracy"], baseline["macro_f1"]])
    print(
        "NumPy & sklearn match: accuracy",
        cm.trace() / len(y),
        "macro P/R/F1",
        stats.mean(1),
        "binary AUROC",
        auc,
        "retained",
        keep.sum(),
        "normal correct",
        cm[0, 0],
    )
    return {
        "images": len(y),
        "onnx_sha256": report["onnx_sha256"],
        "macro_precision_recall_f1": stats.mean(1).tolist(),
        "retained": int(keep.sum()),
        "binary_confusion": binary.tolist(),
        "per_class_f1_ci": dict(zip(names, ci[2:].tolist(), strict=True)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--id", default="final-review")
    parser.add_argument("--predict", action="store_true")
    parser.add_argument("--score", action="store_true")
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if (
        not __debug__
        or not (args.predict or args.score)
        or args.record
        and not args.score
    ):
        parser.error("Use --predict and/or --score [--record], with assertions enabled")
    if Path(args.id).name != args.id or not args.id or args.id in {".", ".."}:
        parser.error("Use a new audit directory name, not a path")
    root = ROOT / ".cache/replay" / args.id
    if args.predict:
        predict(root)
    if args.score:
        meta = provenance(
            f"python -m scripts.replay_results --score --record --id {args.id}"
        )
        prediction = read(root / "complete.json")
        validation()
        result = {
            **meta,
            "prediction": prediction,
            "pycocotools": version("pycocotools"),
            "onnxruntime": version("onnxruntime"),
            "numpy": np.__version__,
            "sklearn": version("scikit-learn"),
            "resamples": 1000,
            "seed": 0,
            "unit": "test image",
            "level": 0.95,
            "fabric": detector_score(root),
            "stitch": stitch_score(root),
        }
        if args.record:
            dest = RESULTS / "independent_replay.json"
            if dest.exists():
                raise FileExistsError(dest)
            save(dest, result)
            register(meta, [dest])


if __name__ == "__main__":
    main()
