import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd
import torch
import yaml
from ultralytics import YOLO

from ml.common import (
    CHECKPOINTS,
    FABRIC,
    RESULTS,
    RUNS,
    log,
    provenance,
    read,
    register,
    save,
    sha,
)

EXPERIMENTS = {"E1": ("s", 640), "E2": ("n", 640), "E3": ("s", 960)}
COCO_WEIGHTS = {
    "n": "9b09cc8bf347f0fc8a5f7657480587f25db09b34bf33b0652110fb03a8ad4fef",
    "s": "646f8bc3fe0a656803d95c294f7852321748cb29d13466a1af8862e2db384a1b",
}
AP = "metrics/mAP50-95(B)"
AP50 = "metrics/mAP50(B)"


def weights(variant):
    path = CHECKPOINTS / f"yolo26{variant}.pt"
    if not path.exists():
        partial = path.with_suffix(".part")
        subprocess.run(
            [
                "curl",
                "-fsSL",
                "--retry",
                "3",
                "-o",
                str(partial),
                f"https://github.com/ultralytics/assets/releases/download/v8.4.0/{path.name}",
            ],
            check=True,
        )
        if sha(partial) != COCO_WEIGHTS[variant]:
            raise ValueError(f"Unexpected release asset: {path.name}")
        partial.replace(path)
    if sha(path) != COCO_WEIGHTS[variant]:
        raise ValueError(f"Unexpected COCO checkpoint: {path.name}")
    return path


def curves(df, output):
    fig, axes = plt.subplots(2, 2, figsize=(11, 7), layout="constrained")
    regression = "dfl_loss" if "train/dfl_loss" in df else "l1_loss"
    for ax, key in zip(axes.flat, ("box_loss", "cls_loss", regression, "mAP")):
        cols = [c for c in df if key in c]
        for c in cols:
            ax.plot(df["epoch"], df[c], label=c, marker="." if len(df) < 3 else None)
        if cols:
            ax.legend()
            ax.set_xlabel("Epoch")
        else:
            ax.set_visible(False)
    fig.savefig(output)
    plt.close(fig)


def archive(directory, run, seconds):
    name = directory.name
    dest = RESULTS / name
    dest.mkdir(exist_ok=False)
    for file in ("args.yaml", "results.csv"):
        shutil.copyfile(directory / file, dest / file)
    df = pd.read_csv(dest / "results.csv", skipinitialspace=True)
    best = df.sort_values([AP, AP50], ascending=False).iloc[0]
    checkpoint = directory / "weights/best.pt"
    summary = dict(
        run,
        run_id=name,
        wall_s=seconds,
        epochs=len(df),
        best_epoch=int(best.epoch),
        val_map=float(best[AP]),
        val_map50=float(best[AP50]),
        checkpoint_sha256=sha(checkpoint),
        checkpoint_bytes=checkpoint.stat().st_size,
    )
    save(dest / "run.json", summary)
    curves(df, dest / "curves.png")
    register(run, list(dest.iterdir()))
    log(
        run,
        f"Completed `{name}` in {seconds:.1f} s. Validation mAP50-95 {best[AP]:.5f}, "
        f"mAP50 {best[AP50]:.5f}. [Full configuration](results/{name}/args.yaml).",
    )
    print(json.dumps(summary), flush=True)


def train(args):
    if not __debug__:
        raise RuntimeError("Training requires assertions enabled")
    if any(
        c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
        for c in args.suffix
    ):
        raise ValueError("Use a simple run suffix")
    variant, size = EXPERIMENTS[args.experiment]
    name = (
        f"fabric-{args.experiment}-seed{args.seed}"
        + ("-benchmark" if args.benchmark else "")
        + args.suffix
    )
    directory = RUNS / name
    if directory.exists() or (RESULTS / name).exists():
        raise FileExistsError(f"{name} exists; use a new --suffix")
    audit = read(RESULTS / "fabric_audit.json")
    assert audit["source"] == read(FABRIC / ".source.json")
    assert not (audit["cross_split_groups"] or audit["cross_split_sha256"])
    cuda = torch.cuda.is_available()
    epochs = 1 if args.benchmark else args.epochs
    pretrained = weights(variant)
    run = provenance("python -m ml.training.train_fabric " + " ".join(sys.argv[1:]))
    run.update(
        seed=args.seed,
        experiment=args.experiment,
        benchmark=args.benchmark,
        gpu=torch.cuda.get_device_name(0) if cuda else "CPU",
        pretrained_sha256=sha(pretrained),
    )
    config = {
        "data": str(FABRIC / "data.yaml"),
        "project": str(RUNS),
        "name": name,
        "device": 0 if cuda else "cpu",
        "imgsz": size,
        "batch": args.batch,
        "workers": args.workers,
        "cache": "disk",
        "epochs": epochs,
        "patience": 30,
        "seed": args.seed,
        "deterministic": True,
        "nms": False,
        "max_det": 300,
        "amp": cuda,
        "plots": False,
        "degrees": 0.0,
        "flipud": 0.5,
        "fliplr": 0.5,
        "mosaic": 1.0,
        "close_mosaic": min(10, epochs - 1),
        "hsv_h": 0.01,
        "hsv_s": 0.3,
        "hsv_v": 0.25,
        "scale": 0.5,
        "translate": 0.1,
        "shear": 0.0,
        "perspective": 0.0,
    }
    log(
        run,
        f"Starting `{name}` on {run['gpu']} from `{pretrained.name}`. "
        f"Seed {args.seed}, epochs {epochs}, batch {args.batch}, side {size}, workers {args.workers}.",
    )
    start = time.perf_counter()
    try:
        model = YOLO(str(pretrained))
        assert model.model.yaml["end2end"]
        model.train(**config)
        assert Path(model.trainer.save_dir).resolve() == directory
        archive(directory, run, time.perf_counter() - start)
    except Exception as exc:
        log(
            run,
            f"`{name}` interrupted after {time.perf_counter() - start:.1f} s: {type(exc).__name__}.",
        )
        raise


def freeze():
    target = RESULTS / "fabric_selection.json"
    if target.exists():
        raise FileExistsError(target)
    missing = [
        exp
        for exp in EXPERIMENTS
        if not (RESULTS / f"fabric-{exp}-seed0/run.json").is_file()
    ]
    if missing:
        raise SystemExit(f"Cannot freeze: waiting for {', '.join(missing)}")
    candidates = []
    for exp, (variant, size) in EXPERIMENTS.items():
        name = f"fabric-{exp}-seed0"
        directory = RESULTS / name
        run = read(directory / "run.json")
        args = yaml.safe_load((directory / "args.yaml").read_text())
        if (
            run["run_id"] != name
            or run["seed"] != 0
            or run["benchmark"]
            or run["experiment"] != exp
            or args["imgsz"] != size
            or not args["model"].endswith(f"yolo26{variant}.pt")
            or args["split"] != "val"
            or args["nms"] is not False
            or not args["deterministic"]
            or args["seed"] != 0
            or sha(RUNS / name / "weights/best.pt") != run["checkpoint_sha256"]
        ):
            raise ValueError(f"Invalid selection candidate: {name}")
        history = pd.read_csv(directory / "results.csv", skipinitialspace=True)
        best = history.sort_values([AP, AP50], ascending=False).iloc[0]
        if (run["val_map"], run["val_map50"]) != (best[AP], best[AP50]):
            raise ValueError(f"Validation scores do not match {name} history")
        curves(history, directory / "curves.png")
        candidates.append(run)
    winner = max(candidates, key=lambda c: (c["val_map"], c["val_map50"]))
    run = provenance("python -m ml.training.train_fabric --freeze")
    save(target, {**run, "selected": winner, "candidates": candidates})
    plot = RESULTS / "fabric_training_curves.png"
    shutil.copyfile(RESULTS / winner["run_id"] / "curves.png", plot)
    register(
        run, [target, plot, *(RESULTS / c["run_id"] / "curves.png" for c in candidates)]
    )
    log(
        run,
        f"Frozen before test: `{winner['run_id']}` by validation mAP50-95 then mAP50, seed zero. "
        f"Checkpoint SHA-256 `{winner['checkpoint_sha256']}`.",
    )
    print("Selected:", winner["run_id"], winner["val_map"], winner["val_map50"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--experiment", choices=EXPERIMENTS, default="E1")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--epochs", type=int, default=150)
    parser.add_argument("--batch", type=int, default=4)
    parser.add_argument(
        "--workers", type=int, default=0 if sys.platform == "win32" else 2
    )
    parser.add_argument("--benchmark", action="store_true")
    parser.add_argument("--suffix", default="")
    parser.add_argument("--freeze", action="store_true")
    opts = parser.parse_args()
    freeze() if opts.freeze else train(opts)
