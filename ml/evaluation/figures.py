"""Plots only read cached scoring inputs and report values."""

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Rectangle
from PIL import Image, ImageOps

from ml.common import FABRIC
from ml.evaluation.detection import match

PALETTE = [
    "#56B4E9",
    "#E69F00",
    "#009E73",
    "#CC79A7",
    "#F0E442",
    "#0072B2",
    "#D55E00",
    "#88CCEE",
    "#AA4499",
    "#44AA99",
    "#DDCC77",
]


def finish(fig, path):
    fig.savefig(path, dpi=115, bbox_inches="tight")
    plt.close(fig)
    return path


def confusion(matrix, title, path):
    labels = matrix["labels"]
    values = np.asarray(matrix["normalized"])
    fig, ax = plt.subplots(figsize=(10, 9), layout="constrained")
    ax.imshow(values, vmin=0, vmax=1, cmap="Blues")
    ax.set_xticks(range(len(labels)), labels, rotation=45, ha="right")
    ax.set_yticks(range(len(labels)), labels)
    ax.set(
        xlabel="Predicted class",
        ylabel="Actual class",
        title=title + " / normalized by actual class",
    )
    for (i, j), value in np.ndenumerate(values):
        count = matrix["counts"][i][j]
        if count:
            ax.text(
                j,
                i,
                f"{value:.1%}\n({count})",
                ha="center",
                va="center",
                fontsize=9,
                color="white" if value > 0.5 else "#122033",
            )
    return finish(fig, path)


def overlay(ax, image, objects, names, *, truth, focus):
    ax.imshow(image)
    ax.axis("off")
    for item in objects:
        cls = item["class_id"]
        box = item["box" if truth else "bbox_xyxy_norm"]
        left, top, right, bottom = box
        x, y = left * image.width, top * image.height
        w, h = (right - left) * image.width, (bottom - top) * image.height
        color = PALETTE[cls]
        secondary = focus is not None and box != focus
        for width, stroke in [(3.5, "#112233"), (2, color)]:
            ax.add_patch(
                Rectangle(
                    (x, y),
                    w,
                    h,
                    fill=False,
                    edgecolor=stroke,
                    linewidth=width / 2 if secondary else width,
                )
            )
        if secondary or (focus is None and len(objects) > 3):
            continue
        text = names[cls] if truth else f"{names[cls]} {item['confidence']:.0%}"
        ax.annotate(
            text,
            (x if left < 0.65 else x + w, y),
            ha="left" if left < 0.65 else "right",
            va="bottom" if top > 0.1 else "top",
            fontsize=8,
            color="white",
            bbox={"facecolor": "#112233", "edgecolor": color, "pad": 2},
        )


def gallery(records, report, split, path, *, failures):
    rows = {r["filename"]: r for r in records}
    chosen = []
    names = list(report["per_class"])
    threshold = report["threshold"]
    if not failures:
        for row in records:
            shown = [d for d in row["detections"] if d["confidence"] >= threshold]
            if (
                shown
                and len(shown) == len(row["targets"])
                and (match(shown, row["targets"], [0.5]) >= 0).all()
            ):
                chosen.append((row["filename"], "Matched", {}))
                if len(chosen) == 2:
                    break
    seen = set()
    for kind, examples in report["examples"].items():
        added = 0
        for example in examples:
            filename = example["filename"]
            if filename not in seen:
                chosen.append((filename, kind.replace("_", " ").capitalize(), example))
                seen.add(filename)
                added += 1
            if added == (2 if failures else 1):
                break
    fig, axes = plt.subplots(
        max(len(chosen), 1),
        2,
        figsize=(10, max(len(chosen), 1) * 3.4),
        squeeze=False,
        layout="constrained",
    )
    if not chosen:
        for ax in axes.flat:
            ax.axis("off")
        axes[0, 0].text(0, 0.5, "No qualifying examples.")
    for (file, label, example), (gt, pred) in zip(chosen, axes):
        row = rows[file]
        with Image.open(FABRIC / "BDFD9_v3" / split / "images" / file) as source:
            im = ImageOps.exif_transpose(source).convert("RGB")
        im.thumbnail((700, 550))
        overlay(gt, im, row["targets"], names, truth=True, focus=example.get("gt_box"))
        gt.set_title(f"{file} / ground truth", fontsize=10)
        overlay(
            pred,
            im,
            [d for d in row["detections"] if d["confidence"] >= threshold],
            names,
            truth=False,
            focus=example.get("pred_box"),
        )
        pred.set_title(f"{label} / predictions at {threshold:.0%}", fontsize=10)
    fig.suptitle(f"BDFD9 {split} | Nath et al. (CC BY 4.0) | resized, annotated")
    return finish(fig, path)


def fabric_figures(records, report, split, directory):
    paths = [
        confusion(
            report["confusion"],
            f"Fabric / {split}",
            directory / "fabric_confusion_matrix.png",
        )
    ]
    classes = report["per_class"]
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    for i, (name, metrics) in enumerate(classes.items()):
        ax.step(
            report["recall_grid"],
            metrics["pr50"],
            where="post",
            label=name,
            color=PALETTE[i],
            linewidth=2,
            linestyle=["-", "--", "-."][i % 3],
        )
    ax.set(
        xlim=(0, 1),
        ylim=(0, 1.02),
        xlabel="Recall",
        ylabel="Interpolated precision",
        title=f"BDFD9 {split} / precision-recall at IoU 0.50",
    )
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    ax.grid(alpha=0.2)
    paths.append(finish(fig, directory / "fabric_pr_curve.png"))
    fig, ax = plt.subplots(figsize=(10, 6), layout="constrained")
    y = np.arange(len(classes))
    for key, label, dy, color in [
        ("ap50", "AP50", -0.19, "#12796e"),
        ("ap50_95", "AP50-95", 0.19, "#30538b"),
    ]:
        scores = [r[key] for r in classes.values()]
        bounds = np.array([r[key] for r in report["ci"]["per_class"]])
        ax.barh(y + dy, scores, height=0.35, label=label, color=color)
        ax.hlines(y + dy, bounds[:, 0], bounds[:, 1], color="black", linewidth=1.4)
    ax.set_yticks(y, classes.keys())
    ax.set(xlim=(0, 1), title=f"BDFD9 {split} / AP with image-bootstrap 95% intervals")
    ax.invert_yaxis()
    ax.legend(loc="upper left", bbox_to_anchor=(1, 1))
    paths.append(finish(fig, directory / "fabric_per_class_ap.png"))
    for failures, suffix in [(False, "predictions_grid"), (True, "failure_cases")]:
        paths.append(
            gallery(
                records,
                report,
                split,
                directory / f"fabric_{suffix}.png",
                failures=failures,
            )
        )
    return paths
