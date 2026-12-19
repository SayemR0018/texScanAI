"""Profile finished candidates on validation inputs only; never use latency for selection."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np
import onnx
import torch
import yaml
from PIL import Image
from ultralytics import YOLO

from ml.common import FABRIC, RESULTS, RUNS, provenance, read, register, save, sha
from ml.inference.fabric import boxes_from_rows, cpu_session, letterbox, timed_forward
from ml.training.train_fabric import EXPERIMENTS


def checkpoint(run):
    directory = RUNS / run["run_id"]
    best = directory / "weights/best.pt"
    if sha(best) != run["checkpoint_sha256"]:
        raise ValueError(f"Unexpected checkpoint in {directory}")
    return best


def export_candidate(run):
    best = checkpoint(run)
    config = yaml.safe_load((RESULTS / run["run_id"] / "args.yaml").read_text())
    assert config["split"] == "val" and config["nms"] is False
    names = read(RESULTS / "fabric_audit.json")["names"]
    torch.set_num_threads(1)
    model = YOLO(str(best))
    assert [model.names[i] for i in range(len(model.names))] == names
    side = config["imgsz"]
    parameters = sum(p.numel() for p in model.model.parameters())
    graph = Path(
        model.export(
            format="onnx",
            imgsz=side,
            device="cpu",
            opset=17,
            batch=1,
            dynamic=False,
            nms=False,
            half=False,
            simplify=False,
            max_det=config["max_det"],
        )
    )
    onnx.checker.check_model(str(graph))
    return graph, side, names, parameters


def profile(run, count=100):
    graph, side, names, parameters = export_candidate(run)
    session = cpu_session(graph)
    images = sorted(
        p
        for p in (FABRIC / "BDFD9_v3/valid/images").iterdir()
        if p.suffix.lower() in {".jpg", ".jpeg", ".webp", ".png"}
    )
    indices = np.random.default_rng(0).choice(len(images), count + 5, replace=False)
    latencies = []
    for i in indices:
        with Image.open(images[i]) as im:
            batch, transform = letterbox(im, side)
        rows, elapsed = timed_forward(session, batch)
        boxes_from_rows(rows, transform, names, 0.001)
        latencies.append(elapsed)
    warm = latencies[5:]
    return {
        "run_id": run["run_id"],
        "seed": run["seed"],
        "side": side,
        "epochs": run["epochs"],
        "best_epoch": run["best_epoch"],
        "val_map": run["val_map"],
        "val_map50": run["val_map50"],
        "train_wall_s": run["wall_s"],
        "parameters_before_export": parameters,
        "onnx_bytes": graph.stat().st_size,
        "onnx_sha256": sha(graph),
        "output_shape": list(rows.shape),
        "val_cpu_median_ms": float(np.median(warm)),
        "val_cpu_p95_ms": float(np.percentile(warm, 95)),
        "profile_count": len(warm),
        "cpu_threads": 1,
    }


def compare():
    run = provenance("python -m ml.training.compare_fabric")
    candidates = [read(RESULTS / f"fabric-{exp}-seed0/run.json") for exp in EXPERIMENTS]
    profiles = [profile(c) for c in candidates]
    report = RESULTS / "fabric_comparison.json"
    table = report.with_suffix(".csv")
    save(
        report,
        {
            **run,
            "method": "ONNX CPU forward only, validation images, 5 warmups",
            "candidates": profiles,
        },
    )
    with table.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=profiles[0])
        writer.writeheader()
        writer.writerows(profiles)
    register(run, [report, table])
    print(json.dumps(profiles, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-benchmark", action="store_true")
    if parser.parse_args().check_benchmark:
        benchmark = read(RESULTS / "fabric-E1-seed0-benchmark/run.json")
        print(json.dumps(profile(benchmark, count=10)))
    else:
        compare()
