"""Seeded, two-stage fine-tuning. The training process never loads test crops."""

import argparse
import csv
import functools
import operator
import random
import shutil
import subprocess
import sys
import time

import matplotlib.pyplot as plt
import numpy as np
import torch
from PIL import Image, ImageOps
from torch import nn
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms

from ml.audit_stitch import SPLITS, samples
from ml.common import (
    CHECKPOINTS,
    RESULTS,
    RUNS,
    log,
    provenance,
    read,
    register,
    save,
    sha,
)

PRETRAINED = "efficientnet_b0_rwightman-7f5810bc.pth"
DIGEST = "7f5810bc96def8f7552d5b7e68d53c4786f81167d28291b21c0d90e1fca14934"
RUN_ID = "stitch-b0-seed0"
MEAN = [0.485, 0.456, 0.406]
STD = [0.229, 0.224, 0.225]


def build(nc, pretrained=False):
    net = models.efficientnet_b0(weights=None)
    if pretrained:
        path = CHECKPOINTS / PRETRAINED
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
                    f"https://download.pytorch.org/models/{PRETRAINED}",
                ],
                check=True,
            )
            if sha(partial) != DIGEST:
                raise ValueError("Unexpected ImageNet release")
            partial.replace(path)
        if sha(path) != DIGEST:
            raise ValueError("Unexpected ImageNet checkpoint")
        net.load_state_dict(torch.load(path, map_location="cpu", weights_only=True))
    net.classifier[1] = nn.Linear(net.classifier[1].in_features, nc)
    return net


class Crops(Dataset):
    def __init__(self, split):
        self.data = samples(split)
        augment = (
            [
                transforms.RandomHorizontalFlip(),
                transforms.RandomVerticalFlip(),
                transforms.ColorJitter(brightness=0.1, contrast=0.1),
            ]
            if split == "train"
            else []
        )
        self.transform = transforms.Compose(
            [*augment, transforms.ToTensor(), transforms.Normalize(MEAN, STD)]
        )

    def __len__(self):
        return len(self.data)

    def __getitem__(self, i):
        path, label = self.data[i]
        with Image.open(path) as im:
            return self.transform(ImageOps.exif_transpose(im).convert("RGB")), label


def epoch(net, loader, loss_fn, device, nc, optimizer=None, scaler=None):
    training = optimizer is not None
    net.train(training)
    if not next(net.features.parameters()).requires_grad:
        net.features.eval()
    confusion = torch.zeros(nc, nc, dtype=torch.long, device=device)
    total = torch.zeros((), device=device)
    for images, labels in loader:
        images = images.to(device, non_blocking=True)
        labels = labels.to(device, non_blocking=True)
        if training:
            optimizer.zero_grad(set_to_none=True)
        with (
            torch.set_grad_enabled(training),
            torch.autocast(device.type, enabled=training and device.type == "cuda"),
        ):
            scores = net(images)
            loss = loss_fn(scores, labels)
        if training:
            scaler.scale(loss).backward()
            scaler.step(optimizer)
            scaler.update()
        total += loss.detach() * len(labels)
        indexes = labels * nc + scores.detach().argmax(1)
        confusion += torch.bincount(indexes, minlength=nc * nc).view(nc, nc)
    cm = confusion.cpu().numpy()
    f1 = 2 * cm.diagonal() / np.maximum(1, cm.sum(0) + cm.sum(1))
    return {
        "loss": total.item() / cm.sum().item(),
        "accuracy": float(cm.trace() / cm.sum()),
        "macro_f1": float(f1.mean()),
    }


def train(batch, workers):
    if not __debug__:
        raise RuntimeError("Training requires assertions enabled")
    if (RESULTS / RUN_ID).exists():
        raise FileExistsError(
            "Archived classifier exists; use a separate experiment checkout"
        )
    seed = 0
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark = False
    torch.set_num_threads(2)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    audit = read(RESULTS / "stitch_audit.json")
    manifest = read(SPLITS)
    assert all(audit[k] == v for k, v in manifest.items())
    parts = manifest["fabrics"]
    assert (
        len(set(functools.reduce(operator.iadd, parts.values(), [])))
        == sum(map(len, parts.values()))
        == 11
    )
    nc = len(manifest["classes"])
    directory = RUNS / RUN_ID
    weights = directory / "weights"
    weights.mkdir(parents=True, exist_ok=False)
    best_path = weights / "best.pt"
    run = provenance("python -m ml.training.train_stitch " + " ".join(sys.argv[1:]))
    config = {
        "run_id": RUN_ID,
        "seed": seed,
        "deterministic": True,
        "batch": batch,
        "workers": workers,
        "optimizer": "AdamW",
        "weight_decay": 1e-4,
        "label_smoothing": 0.1,
        "patience": 6,
        "phases": [["head", 5, 1e-3], ["full", 25, 1e-4]],
        "normalization": [MEAN, STD],
        "augmentation": {
            "horizontal_flip": 0.5,
            "vertical_flip": 0.5,
            "brightness": 0.1,
            "contrast": 0.1,
        },
        "pretrained_sha256": DIGEST,
        "split_sha256": sha(SPLITS),
        "input_size": 224,
        "device": torch.cuda.get_device_name(0) if device.type == "cuda" else "cpu",
        "torch": str(torch.__version__),
    }
    counts = np.array(audit["split_counts"]["train"])
    config["class_weights"] = (counts.sum() / (nc * counts)).tolist()
    save(directory / "args.json", {**run, **config})
    log(
        run,
        f"Starting {RUN_ID} on {config['device']}, seed {seed}, batch {batch}. "
        "Frozen head then full network, selecting by held-out fabric validation macro-F1.",
    )
    start = time.perf_counter()
    net = build(nc, True).to(device)
    loaders = [
        DataLoader(
            Crops(split),
            batch_size=batch,
            shuffle=split == "train",
            num_workers=workers,
            persistent_workers=workers > 0,
            pin_memory=device.type == "cuda",
            generator=torch.Generator().manual_seed(seed),
        )
        for split in ("train", "valid")
    ]
    scaler = torch.amp.GradScaler(device.type, enabled=device.type == "cuda")
    criterion = nn.CrossEntropyLoss(
        weight=torch.tensor(config["class_weights"], device=device),
        label_smoothing=config["label_smoothing"],
    )
    rows = []
    best = -1
    best_epoch = 0
    for phase, epochs, lr in config["phases"]:
        net.features.requires_grad_(phase == "full")
        optimizer = torch.optim.AdamW(
            (p for p in net.parameters() if p.requires_grad),
            lr=lr,
            weight_decay=config["weight_decay"],
        )
        scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, epochs)
        for i in range(epochs):
            row = {
                "epoch": len(rows) + 1,
                "phase": phase,
                "lr": optimizer.param_groups[0]["lr"],
            }
            for split, loader in zip(("train", "valid"), loaders, strict=True):
                options = (
                    {"optimizer": optimizer, "scaler": scaler}
                    if split == "train"
                    else {}
                )
                metrics = epoch(net, loader, criterion, device, nc, **options)
                row.update({f"{split}_{k}": v for k, v in metrics.items()})
            row["wall_s"] = time.perf_counter() - start
            if not np.isfinite([row["train_loss"], row["valid_loss"]]).all():
                raise ValueError("Non-finite training loss")
            if row["valid_macro_f1"] > best:
                best = row["valid_macro_f1"]
                best_epoch = row["epoch"]
                torch.save(net.state_dict(), weights / "best.part")
                (weights / "best.part").replace(best_path)
            with (directory / "results.csv").open("a", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=row)
                if not rows:
                    writer.writeheader()
                writer.writerow(row)
            print(row, flush=True)
            rows.append(row)
            if phase == "full":
                scheduler.step()
                if (
                    i + 1 >= config["patience"]
                    and row["epoch"] - best_epoch >= config["patience"]
                ):
                    break
    output = RESULTS / RUN_ID
    output.mkdir(exist_ok=False)
    for name in ["args.json", "results.csv"]:
        shutil.copyfile(directory / name, output / name)
    summary = {
        **run,
        **config,
        "best_epoch": best_epoch,
        "val_macro_f1": best,
        "epochs": len(rows),
        "wall_s": time.perf_counter() - start,
        "checkpoint_sha256": sha(best_path),
        "parameters": sum(p.numel() for p in net.parameters()),
    }
    save(output / "run.json", summary)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4), layout="constrained")
    for ax, metric in zip(axes, ("loss", "accuracy", "macro_f1"), strict=True):
        for split in ("train", "valid"):
            ax.plot(
                [r["epoch"] for r in rows],
                [r[f"{split}_{metric}"] for r in rows],
                label=split,
            )
        ax.axvline(best_epoch, ls=":", color="#444444")
        ax.set(xlabel="Epoch", title=metric)
        ax.legend()
    chart = RESULTS / "stitch_training_curves.png"
    fig.savefig(chart)
    register(run, [*output.iterdir(), chart])
    log(
        run,
        f"Frozen before test: {RUN_ID}, epoch {best_epoch}, validation macro-F1 {best:.5f}, "
        f"{summary['wall_s']:.1f} seconds, checkpoint `{summary['checkpoint_sha256']}`.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", type=int, default=24)
    parser.add_argument(
        "--workers", type=int, default=0 if sys.platform == "win32" else 1
    )
    args = parser.parse_args()
    train(args.batch, args.workers)
