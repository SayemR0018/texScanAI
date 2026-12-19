"""Summarize cached detector outputs without loading or changing any model."""

import csv
from collections import defaultdict

import numpy as np

from ml.common import FABRIC
from ml.evaluation.bootstrap_ci import intervals
from ml.evaluation.detection import RECALL_GRID, iou_matrix, match, rankings


def summarize(records, names, threshold, *, curves=False):
    overall, by_class = rankings(records, len(names))
    per_class = {}
    for name, ranking in zip(names, by_class, strict=True):
        ap = ranking.ap()
        row = {"support": int(ranking.truth.sum()), **ranking.metrics(threshold)}
        if ap is not None:
            values, precision = ap
            row.update(ap50=float(values[0]), ap50_95=float(values.mean()))
            if curves:
                row["pr50"] = precision.tolist()
        per_class[name] = row
    represented = [r for r in per_class.values() if r["support"]]
    report = {
        "images": len(records),
        "instances": int(overall.truth.sum()),
        "represented_classes": [r for r in per_class if per_class[r]["support"]],
        "map50": float(np.mean([r["ap50"] for r in represented]))
        if represented
        else None,
        "map50_95": float(np.mean([r["ap50_95"] for r in represented]))
        if represented
        else None,
        **overall.metrics(threshold),
    }
    if curves:
        report.update(
            per_class=per_class,
            recall_grid=RECALL_GRID.tolist(),
            ci=intervals(by_class),
        )
    return report


def breakdown(records, names, threshold):
    with (FABRIC / "BDFD9_v3/dataset_metadata.csv").open(
        encoding="utf-8-sig", newline=""
    ) as f:
        metadata = {row["filename"]: row for row in csv.DictReader(f)}
    out = {}
    for key in ("factory_id", "device"):
        groups = defaultdict(list)
        for row in records:
            groups[metadata[row["filename"]][key]].append(row)
        out[key] = {
            k: summarize(items, names, threshold) for k, items in sorted(groups.items())
        }
    return out


def errors(records, names, threshold):
    """Keep class-aware TPs, then pair leftover overlapping boxes as wrong-class errors."""
    background = len(names)
    counts = np.zeros((background + 1, background + 1), dtype=int)
    buckets = {label: [0, 0] for label in ("<0.1%", "0.1% to <1%", "1% to <2%", ">=2%")}
    examples = {k: [] for k in ("false_positive", "false_negative", "wrong_class")}
    for row in records:
        filename = row["filename"]
        truth = row["targets"]
        shown = [d for d in row["detections"] if d["confidence"] >= threshold]
        assignments = match(shown, truth, [0.5])[:, 0]
        hits = {int(j) for j in assignments if j != -1}
        unmatched = []
        for j, target in enumerate(truth):
            index = int(
                np.searchsorted([0.001, 0.01, 0.02], target["area"], side="right")
            )
            bucket = list(buckets.values())[index]
            bucket[1] += 1
            bucket[0] += j in hits
            if j in hits:
                counts[target["class_id"], target["class_id"]] += 1
            else:
                unmatched.append(target)
        extras = [d for d, j in zip(shown, assignments, strict=True) if j == -1]
        cross = match(extras, unmatched, [0.5], class_aware=False)[:, 0]
        for d, j in zip(extras, cross, strict=True):
            pred = d["class_id"]
            actual = unmatched[j]["class_id"] if j >= 0 else background
            counts[actual, pred] += 1
            kind = "wrong_class" if j >= 0 else "false_positive"
            examples[kind].append(
                {
                    "filename": filename,
                    "score": d["confidence"],
                    "prediction": names[pred],
                    "actual": names[actual] if j >= 0 else None,
                    "pred_box": d["bbox_xyxy_norm"],
                    "gt_box": unmatched[j]["box"] if j >= 0 else None,
                }
            )
        for j, target in enumerate(unmatched):
            if j in cross:
                continue
            cls = target["class_id"]
            counts[cls, background] += 1
            same = [d for d in row["detections"] if d["class_id"] == cls]
            overlaps = iou_matrix([d["bbox_xyxy_norm"] for d in same], [target["box"]])
            best_iou = float(overlaps.max(initial=0))
            examples["false_negative"].append(
                {
                    "filename": filename,
                    "actual": names[cls],
                    "gt_box": target["box"],
                    "area": target["area"],
                    "best_same_class_iou": best_iou,
                    "score": 1 - best_iou,
                }
            )
    for kind, cases in examples.items():
        cases.sort(key=lambda x: -x["score"])
        examples[kind] = cases[:12]
    totals = counts.sum(axis=1, keepdims=True)
    return {
        "confusion": {
            "labels": [*names, "Background"],
            "counts": counts.tolist(),
            "normalized": (counts / np.maximum(totals, 1)).tolist(),
            "axes": "Rows: ground truth. Columns: prediction. Unmatched predictions in the last row.",
        },
        "recall_by_area": {
            key: {"recalled": tp, "support": n, "recall": tp / n if n else None}
            for key, (tp, n) in buckets.items()
        },
        "examples": examples,
    }


def analyze(records, names, threshold):
    summary = summarize(records, names, threshold, curves=True)
    summary.update(errors(records, names, threshold))
    summary["breakdown"] = breakdown(records, names, threshold)
    cm = np.array(summary["confusion"]["counts"])
    assert cm.trace() == summary["tp"]
    assert cm[:-1, :].sum() == summary["instances"]
    assert cm[:, :-1].sum() == summary["tp"] + summary["fp"]
    assert (
        sum(r["recalled"] for r in summary["recall_by_area"].values()) == summary["tp"]
    )
    return summary
