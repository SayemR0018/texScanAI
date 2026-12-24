"""Freeze the abstention threshold on validation; report unfiltered test metrics."""

import argparse
import csv
import time

import matplotlib.pyplot as plt
import numpy as np
import onnx
import torch
from PIL import Image
from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    roc_auc_score,
    roc_curve,
)

from ml.audit_stitch import SPLITS, samples
from ml.common import (
    MODELS,
    RESULTS,
    RUNS,
    log,
    provenance,
    read,
    register,
    require_pretest_commit,
    save,
    sha,
)
from ml.evaluation.figures import confusion, finish
from ml.evaluation.prediction_cache import predict_once
from ml.inference.fabric import cpu_session, timed_forward
from ml.inference.stitch import preprocess, softmax
from ml.training.reference import stitch_model
from ml.training.train_stitch import RUN_ID


def export(summary, graph):
    net = stitch_model(graph.with_suffix(".pt"), summary)
    side = summary["input_size"]
    with torch.inference_mode():
        torch.onnx.export(
            net,
            torch.zeros((1, 3, side, side)),
            graph,
            opset_version=17,
            dynamo=False,
            input_names=["images"],
            output_names=["logits"],
        )
    onnx.checker.check_model(str(graph))


def infer(split, summary, graph, *, cache=None):
    session = cpu_session(graph)
    pairs = samples(split)
    targets = np.array([label for _, label in pairs])

    def predict(path):
        with Image.open(path) as im:
            batch, _ = preprocess(im, summary)
        logits, ms = timed_forward(session, batch)
        return {"probs": softmax(logits).tolist(), "ms": ms}

    identity = {
        "split": split,
        "sha256": sha(graph),
        "split_sha256": sha(SPLITS),
        "normalization": summary["normalization"],
    }
    records = predict_once(
        cache if cache is not None else RUNS / RUN_ID / f"{split}_predictions",
        identity,
        [p for p, _ in pairs],
        predict,
    )
    return (
        targets,
        np.array([r["probs"] for r in records]),
        np.array([r["ms"] for r in records]),
    )


def freeze(summary, graph):
    path = RESULTS / "stitch_operating_point.json"
    if path.exists():
        point = read(path)
        if (
            point["onnx_sha256"] != sha(graph)
            or point["checkpoint_sha256"] != summary["checkpoint_sha256"]
        ):
            raise ValueError("Classifier differs from the validation freeze")
        return point
    run = provenance("python -m ml.evaluation.evaluate_stitch --freeze-only")
    export(summary, graph)
    y, p, _ = infer("valid", summary, graph)
    # Abstain on the least confident validation fifth, without tuning on test.
    threshold = float(np.quantile(p.max(axis=1), 0.2))
    keep = p.max(axis=1) >= threshold
    point = {
        **run,
        "threshold": threshold,
        "coverage": float(keep.mean()),
        "accuracy_when_retained": float((p.argmax(axis=1)[keep] == y[keep]).mean()),
        "checkpoint_sha256": summary["checkpoint_sha256"],
        "onnx_sha256": sha(graph),
    }
    save(path, point)
    register(run, [path])
    log(
        run,
        f"Frozen before classifier test: validation max-softmax 20th percentile {threshold:.6f}. "
        f"Graph `{point['onnx_sha256']}`. Classification scores include uncertain crops.",
    )
    return point


def bootstrap(y, pred, n):
    rng = np.random.default_rng(0)
    draws = []
    for _ in range(1000):
        idx = rng.integers(len(y), size=len(y))
        cm = np.bincount((y * n + pred)[idx], minlength=n * n).reshape(n, n)
        f1 = 2 * cm.diagonal() / np.maximum(1, cm.sum(0) + cm.sum(1))
        draws.append([cm.trace() / cm.sum(), f1.mean()])
    bounds = np.percentile(draws, [2.5, 97.5], axis=0).T
    return {
        "seed": 0,
        "resamples": len(draws),
        "accuracy": bounds[0].tolist(),
        "macro_f1": bounds[1].tolist(),
    }


def evaluate(*, freeze_only=False):
    dest = RESULTS / "stitch_test_report.json"
    if dest.exists():
        print("Already scored:", dest)
        return
    start = time.perf_counter()
    summary = read(RESULTS / RUN_ID / "run.json")
    if sha(SPLITS) != summary["split_sha256"]:
        raise ValueError("Split differs from training")
    split = read(SPLITS)
    names = split["classes"]
    assert names[0] == "Normal"
    graph = RUNS / RUN_ID / "weights/best.onnx"
    if not freeze_only and not (RESULTS / "stitch_operating_point.json").exists():
        raise RuntimeError(
            "First run with --freeze-only and commit the validation decision"
        )
    point = freeze(summary, graph)
    if freeze_only:
        print(
            "Validation complete. Commit run.json, operating point and experiment log before scoring."
        )
        return
    require_pretest_commit(
        RESULTS / RUN_ID / "run.json", RESULTS / "stitch_operating_point.json"
    )
    run = provenance("bash scripts/evaluate_all.sh stitch")
    y, p, ms = infer("test", summary, graph)
    pred = p.argmax(1)
    confidence = p.max(1)
    keep = confidence >= point["threshold"]
    assert len(y) == split["images"]["test"] and np.allclose(p.sum(1), 1)
    stats = classification_report(
        y, pred, target_names=names, output_dict=True, zero_division=0
    )
    cm = confusion_matrix(y, pred, labels=np.arange(len(names)))
    matrix = {
        "counts": cm.tolist(),
        "normalized": (cm / cm.sum(1, keepdims=True)).tolist(),
        "labels": names,
    }
    defect = 1 - p[:, 0]
    binary = classification_report(
        y != 0,
        defect >= 0.5,
        output_dict=True,
        zero_division=0,
        target_names=["normal", "defect"],
    )
    fpr, tpr, _ = roc_curve(y != 0, defect)
    bins = np.minimum((confidence * 15).astype(int), 14)
    ece = sum(
        float(mask.mean())
        * abs(float(confidence[mask].mean()) - float((y[mask] == pred[mask]).mean()))
        for i in range(15)
        if (mask := bins == i).any()
    )
    majority = int(
        np.argmax(read(RESULTS / "stitch_audit.json")["split_counts"]["train"])
    )
    baseline = classification_report(
        y, np.full_like(y, majority), output_dict=True, zero_division=0
    )
    report = {
        **run,
        "run_id": RUN_ID,
        "split": "test",
        "images": len(y),
        "parameters": summary["parameters"],
        "model_bytes": graph.stat().st_size,
        "onnx_sha256": point["onnx_sha256"],
        "accuracy": stats["accuracy"],
        "macro_f1": stats["macro avg"]["f1-score"],
        "per_class": {name: stats[name] for name in names},
        "confusion": matrix,
        "binary": {
            **binary["defect"],
            "auroc": float(roc_auc_score(y != 0, defect)),
            "threshold": 0.5,
        },
        "roc": {"fpr": fpr.tolist(), "tpr": tpr.tolist()},
        "ece": ece,
        "ece_bins": 15,
        "ci": bootstrap(y, pred, len(names)),
        "majority_baseline": {
            "class": names[majority],
            "accuracy": baseline["accuracy"],
            "macro_f1": baseline["macro avg"]["f1-score"],
        },
        "threshold": point["threshold"],
        "coverage": float(keep.mean()),
        "retained_accuracy": float((pred[keep] == y[keep]).mean())
        if keep.any()
        else None,
        "latency": {
            "threads": 1,
            "count": len(ms),
            "median_ms": float(np.median(ms)),
            "p95_ms": float(np.percentile(ms, 95)),
        },
    }
    plots = [
        confusion(matrix, "StitchingNet test", RESULTS / "stitch_confusion_matrix.png")
    ]
    fig, ax = plt.subplots(figsize=(9, 6), layout="constrained")
    ax.barh(names, [stats[name]["f1-score"] for name in names], color="#157a73")
    ax.set(xlim=(0, 1), xlabel="F1", title="StitchingNet / held-out fabrics")
    plots.append(finish(fig, RESULTS / "stitch_per_class_f1.png"))
    fig, ax = plt.subplots(layout="constrained")
    ax.plot(fpr, tpr, label=f"AUROC {report['binary']['auroc']:.3f}")
    ax.plot([0, 1], [0, 1], "k:")
    ax.set(
        xlabel="False positive rate",
        ylabel="True positive rate",
        title="Any defect vs normal",
    )
    ax.legend()
    plots.append(finish(fig, RESULTS / "stitch_roc.png"))
    with (RESULTS / RUN_ID / "results.csv").open() as f:
        history = [
            {k: v if k == "phase" else float(v) for k, v in row.items()}
            for row in csv.DictReader(f)
        ]
    config = MODELS / "stitch_inference_config.json"
    save(
        config,
        {
            "name": "EfficientNet-B0",
            "version": RUN_ID,
            "training_commit": summary["commit"],
            "training": summary,
            "input_size": summary["input_size"],
            "pretrained": "ImageNet-1K V1",
            "dataset": {
                "name": "StitchingNet v1",
                "doi": "10.17632/6tdthsjgfc.1",
                "license": "CC BY-NC 4.0",
                "split": split["images"],
            },
            "sha256": sha(graph),
            "classes": names,
            "threshold": point["threshold"],
            "history": history,
        },
    )
    save(dest, report)
    register(run, [dest, config, *plots])
    log(
        run,
        f"Stitch test accuracy {report['accuracy']:.5f}, macro-F1 {report['macro_f1']:.5f}, "
        f"binary AUROC {report['binary']['auroc']:.5f}, ECE {ece:.5f}. Export and scoring {time.perf_counter() - start:.1f} s.",
    )
    print(
        {
            key: report[key]
            for key in ["accuracy", "macro_f1", "ece", "binary", "latency", "ci"]
        }
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--freeze-only", action="store_true")
    evaluate(freeze_only=parser.parse_args().freeze_only)
