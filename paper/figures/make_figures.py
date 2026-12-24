"""Rebuild vector figures; only photographs and real application captures are raster."""

import csv
import json
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
DATA = ROOT / "docs/results"
SAMPLES = ROOT / "frontend/public/samples"
SCREENS = ROOT / "docs/screenshots"
os.environ["MPLCONFIGDIR"] = str(ROOT / ".cache/mpl")

import matplotlib as mpl

mpl.use("Agg")
import matplotlib.patheffects as effects
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle
from PIL import Image


def load(name):
    return json.loads((DATA / (name + ".json")).read_text(encoding="utf8"))


FAB = load("fabric_test_report")
STC = load("stitch_test_report")
FAUD = load("fabric_audit")
SAUD = load("stitch_audit")
PROOF = load("independent_replay")
QUAL = load("qualitative_predictions")
CMP = load("fabric_comparison")["candidates"]
POSE = load("fabric_operating_point")
INK, BLUE, ORANGE, TEAL = "#193345", "#0072B2", "#C84C00", "#00785C"
SPLITS = {"train": BLUE, "valid": "#E69F00", "test": TEAL}
COLORS = dict(
    zip(FAUD["names"], load("../../frontend/src/samples")["colors"], strict=True)
)
SOURCES = {
    "fig1_architecture": "backend/app/main.py; ml/inference/{fabric,stitch}.py; frontend/src",
    "fig2_pipeline": "fabric_selection.json; *_operating_point.json; docs/EVALUATION_REPORT.md B–C",
    "fig3_fabric_distribution": "fabric_audit.json instances_by_class and split; frontend/src/samples.json colors",
    "fig4_stitch_split": "stitch_audit.json fabrics, counts and classes",
    "fig5_curves": "selected run results.csv training/validation loss and scores; run.json best_epoch",
    "fig6_confusion": "both *_test_report.json confusion.counts (numbers) and normalized (color)",
    "fig7_perclass_ap": "fabric_test_report.json per_class and ci.per_class; stitch_test_report.json per_class; independent_replay.json stitch.per_class_f1_ci",
    "fig8_qualitative": "qualitative_predictions.json files, class, predicted, ground_truth, predictions, display_threshold; frontend/public/samples",
    "fig9_tradeoff": "fabric_comparison.json candidates: side, val_map, val_cpu_median_ms and onnx_bytes",
    "fig10_app": "docs/screenshots/{inspect-1440x900,stitch-inspect}.png from f3f9b57 UI; docs/DEPLOYMENT_EVIDENCE.md",
    "fig11_operating": "fabric_operating_point.json sweep and threshold; stitch_test_report.json roc and binary; independent_replay.json stitch.binary_confusion",
}


def save(fig, key):
    if key not in SOURCES:
        raise ValueError(key)
    fig.savefig(
        OUT / (key + ".pdf"),
        bbox_inches="tight",
        pad_inches=0.035,
        dpi=300,
        metadata={"CreationDate": None, "ModDate": None},
    )
    plt.close(fig)


def short(name):
    return (
        name.replace("Horizontal LineMark", "Horizontal LM")
        .replace("Vertical LineMark", "Vertical LM")
        .replace("Bobbin thread pulling up", "Bobbin pull-up")
        .replace("Stain and damage", "Stain / damage")
    )


def swatches(ax, names):
    for i, name in enumerate(names):
        ax.scatter(
            -0.022,
            i,
            marker="s",
            s=19,
            edgecolor=INK,
            linewidth=0.35,
            color=COLORS[name],
            transform=ax.get_yaxis_transform(),
            clip_on=False,
        )
    ax.tick_params(axis="y", pad=8, length=0)


def diagram(height):
    fig, ax = plt.subplots(figsize=(3.5, height))
    ax.set(xlim=(0, 1), ylim=(0, 1))
    ax.axis("off")

    def node(x, y, w, h, label, tint=0):
        bg = ["#EAF3FA", "#DFF3EC", "#FFF0DE", "#F1F2F4"][tint]
        ax.add_patch(
            FancyBboxPatch(
                (x - w / 2, y - h / 2),
                w,
                h,
                boxstyle="round,pad=0.004,rounding_size=0.025",
                facecolor=bg,
                edgecolor="#607787",
                lw=0.65,
            )
        )
        ax.text(x, y, label, va="center", ha="center", fontsize=7, linespacing=1.25)

    def arrow(a, b, both=False):
        ax.add_patch(
            FancyArrowPatch(
                a,
                b,
                arrowstyle="<|-|>" if both else "-|>",
                lw=0.8,
                mutation_scale=7,
                color=INK,
                shrinkA=0.4,
                shrinkB=0.4,
            )
        )

    return fig, node, arrow


def architecture():
    fig, node, arrow = diagram(1.58)
    node(0.16, 0.73, 0.30, 0.4, "Browser\nPhoto or crop\nReview / export")
    node(0.16, 0.21, 0.30, 0.32, "IndexedDB\nHistory", 3)
    node(0.51, 0.73, 0.26, 0.4, "FastAPI\nDecode\nCheck limits", 2)
    node(0.51, 0.21, 0.26, 0.32, "ONNX Runtime\nCPU", 1)
    node(0.855, 0.73, 0.27, 0.4, "Surface\nDetector\nBoxes", 1)
    node(0.855, 0.21, 0.27, 0.32, "Stitch crop\nClass scores", 1)
    arrow((0.314, 0.73), (0.377, 0.73), True)
    arrow((0.16, 0.524), (0.16, 0.375), True)
    arrow((0.51, 0.524), (0.51, 0.375), True)
    arrow((0.646, 0.21), (0.716, 0.21), True)
    arrow((0.624, 0.38), (0.735, 0.523), True)
    save(fig, "fig1_architecture")
    fig, node, arrow = diagram(1.44)
    for i, (label, tint) in enumerate(
        [
            ("Image audit\nSplit by group", 0),
            ("Fine-tune\nTrain only", 0),
            ("Select epoch\nValidation", 2),
            ("Export ONNX\nVerify digest", 1),
            ("Fix cutoff\nValidation", 2),
            ("Score test\nAudit replay", 3),
        ]
    ):
        center = [0.155, 0.5, 0.845, 0.845, 0.5, 0.155][i]
        node(center, 0.77 if i < 3 else 0.23, 0.29, 0.38, label, tint)
    for a, b in [(0.305, 0.348), (0.65, 0.695)]:
        arrow((a, 0.77), (b, 0.77))
        arrow((b, 0.23), (a, 0.23))
    arrow((0.845, 0.57), (0.845, 0.43))
    save(fig, "fig2_pipeline")


def distributions():
    fig, ax = plt.subplots(figsize=(3.5, 2.25), layout="constrained")
    labels = FAUD["names"]
    y = np.arange(len(labels))
    left = np.zeros(len(labels))
    for split, color in SPLITS.items():
        values = [FAUD["instances_by_class"][split][name] for name in labels]
        ax.barh(
            y,
            values,
            left=left,
            height=0.72,
            color=color,
            label=split.title(),
            edgecolor="white",
            linewidth=0.35,
        )
        left += values
    ax.set_yticks(y, [short(label) for label in labels])
    ax.invert_yaxis()
    swatches(ax, labels)
    ax.set_xlabel("Annotated boxes")
    ax.legend(
        loc="lower left",
        ncol=3,
        bbox_to_anchor=(-0.04, 1),
        columnspacing=1,
        handlelength=1.2,
    )
    save(fig, "fig3_fabric_distribution")

    fig, ax = plt.subplots(figsize=(3.5, 2.48), layout="constrained")
    cols = [c for split in SPLITS for c in SAUD["fabrics"][split]]
    counts = np.array([SAUD["counts"][c] for c in cols]).T
    ax.imshow(counts, aspect="auto", cmap="Blues", vmin=0, vmax=counts.max())
    for (i, j), v in np.ndenumerate(counts):
        ax.text(
            j,
            i,
            str(v),
            ha="center",
            va="center",
            fontsize=6,
            color="white" if v / counts.max() > 0.61 else INK,
        )
    ax.set_yticks(range(len(counts)), list(map(short, SAUD["classes"])))
    ax.set_xticks(range(len(cols)), cols)
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=2)
    start = 0
    for split, c in SPLITS.items():
        end = start + len(SAUD["fabrics"][split])
        ax.text(
            (start + end - 1) / 2,
            1.105,
            split.title(),
            ha="center",
            transform=ax.get_xaxis_transform(),
            fontsize=7,
            weight="bold",
        )
        ax.plot(
            [start - 0.42, end - 0.58],
            [1.085] * 2,
            lw=2,
            color=c,
            transform=ax.get_xaxis_transform(),
            clip_on=False,
        )
        if start:
            ax.axvline(start - 0.5, color="white", lw=1.6)
        start = end
    save(fig, "fig4_stitch_split")


def curves():
    fig, axes = plt.subplots(
        2, 2, figsize=(7.05, 2.88), sharex="col", layout="constrained"
    )
    for col, report in enumerate([FAB, STC]):
        run = report["run_id"]
        best = load(run + "/run")["best_epoch"]
        with (DATA / run / "results.csv").open(
            encoding="utf-8-sig", newline=""
        ) as stream:
            history = list(csv.DictReader(stream, skipinitialspace=True))
        x = [int(row["epoch"]) for row in history]
        series = (
            [
                [
                    ("metrics/mAP50(B)", "Val. mAP50"),
                    ("metrics/mAP50-95(B)", "Val. mAP50–95"),
                ],
                [("train/box_loss", "Train"), ("val/box_loss", "Val.")],
            ]
            if col == 0
            else [
                [("train_macro_f1", "Training"), ("valid_macro_f1", "Validation")],
                [("train_loss", "Train"), ("valid_loss", "Val.")],
            ]
        )
        for row, lines in enumerate(series):
            ax = axes[row, col]
            for (key, label), color, style in zip(
                lines, [BLUE, ORANGE], ["-", "--"], strict=True
            ):
                ax.plot(
                    x,
                    [float(r[key]) for r in history],
                    color=color,
                    ls=style,
                    label=label,
                    lw=1.1,
                )
            ax.axvline(best, color=INK, lw=0.9, ls=":")
            ax.grid(axis="y", alpha=0.25)
            ax.set_xlim(x[0], x[-1])
            ax.legend(
                loc="best", ncol=2, handlelength=1.6, columnspacing=1, fontsize=6.8
            )
        axes[0, col].set_title(
            ("Surface" if not col else "Stitch crop") + f"   /   best epoch {best}",
            loc="left",
        )
        axes[0, col].set_ylim(0, 1.04)
        axes[0, col].set_ylabel(["Mean AP", "Macro F1"][col])
        axes[1, col].set_ylabel(["Box loss", "Cross-entropy"][col])
        axes[1, col].set_xlabel("Epoch")
    save(fig, "fig5_curves")


def confusion():
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.93), layout="constrained")
    for ax, r, title in zip(
        axes, [FAB, STC], ["Surface  /  boxes", "Stitch  /  crops"], strict=True
    ):
        labels = list(map(short, r["confusion"]["labels"]))
        matrix = np.array(r["confusion"]["normalized"])
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=1)
        for (i, j), n in np.ndenumerate(np.array(r["confusion"]["counts"])):
            if n:
                ax.text(
                    j,
                    i,
                    str(n),
                    ha="center",
                    va="center",
                    fontsize=6.4,
                    color="white" if matrix[i, j] > 0.6 else INK,
                )
        ax.set_yticks(range(len(labels)), labels)
        ax.set_xticks(range(len(labels)), [chr(65 + i) for i in range(len(labels))])
        ax.set_yticklabels(
            [f"{label}   {chr(65 + i)}" for i, label in enumerate(labels)]
        )
        ax.tick_params(length=0, pad=3)
        ax.set_title(title, loc="left")
        ax.set_xlabel("Prediction (same letters as rows)")
    save(fig, "fig6_confusion")


def scores():
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 2.55), layout="constrained")
    for ax, r in zip(axes, [FAB, STC], strict=True):
        labels = list(r["per_class"])
        ax.set_xlim(-0.025, 1.025)
        ax.set_xticks(np.linspace(0, 1, 6))
        ax.set_ylim(len(labels) - 0.5, -0.5)
        ax.set_yticks(range(len(labels)), list(map(short, labels)))
        ax.tick_params(axis="y", length=0)
        ax.grid(axis="x", color="#d7e1e6", linewidth=0.55)
        if r is FAB:
            swatches(ax, labels)
        for i, (label, row) in enumerate(r["per_class"].items()):
            if r is FAB:
                bounds = r["ci"]["per_class"][i]
                series = [
                    (i - 0.15, row["ap50"], bounds["ap50"], BLUE, "o", "AP50"),
                    (
                        i + 0.15,
                        row["ap50_95"],
                        bounds["ap50_95"],
                        ORANGE,
                        "D",
                        "AP50–95",
                    ),
                ]
            else:
                series = [
                    (
                        i,
                        row["f1-score"],
                        PROOF["stitch"]["per_class_f1_ci"][label],
                        TEAL,
                        "s",
                        "F1",
                    )
                ]
            for y, point, (lo, hi), color, mark, legend in series:
                ax.plot([lo, hi], [y, y], color=color, zorder=3, lw=1.15)
                ax.plot(
                    point,
                    y,
                    marker=mark,
                    color=color,
                    markersize=3.5,
                    zorder=4,
                    lw=0,
                    label=legend if not i else None,
                )
        ax.legend(
            loc="lower right",
            bbox_to_anchor=(1, 1),
            ncol=2,
            columnspacing=1,
            handlelength=1.1,
        )
        ax.set_title("Surface" if r is FAB else "Stitch", loc="left")
    save(fig, "fig7_perclass_ap")


def draw_box(ax, coords, label, predicted):
    x, y, w, h = coords
    outline = Rectangle(
        (x, y),
        w,
        h,
        facecolor="none",
        edgecolor=COLORS[label],
        lw=1.35,
        linestyle="--" if predicted else "-",
        path_effects=[effects.withStroke(linewidth=2.6, foreground="#141A21")],
    )
    ax.add_patch(outline)


def qualitative():
    fig, axes = plt.subplots(2, 3, figsize=(7.05, 3.6), layout="constrained")
    photos = {sample["file"]: sample for sample in QUAL["fabric"]}
    names = ["BDFD9_0658.jpg", "BDFD9_0339.webp", "BDFD9_1047.jpg"]
    for ax, name in zip(axes[0], names, strict=True):
        item = photos[name]
        with Image.open(SAMPLES / name) as image:
            width, height = image.size
            ax.imshow(image.convert("RGB"))
        for gt in item["ground_truth"]:
            x, y, w, h = gt["box"]
            draw_box(
                ax,
                ((x - w / 2) * width, (y - h / 2) * height, w * width, h * height),
                gt["class"],
                False,
            )
        for p in item["predictions"]:
            if p["confidence"] >= item["display_threshold"]:
                l, t, r, b = p["box_xyxy_norm"]
                draw_box(
                    ax,
                    (l * width, t * height, (r - l) * width, (b - t) * height),
                    p["class"],
                    True,
                )
        labels = " + ".join(g["class"] for g in item["ground_truth"])
        ax.set_title(name.split("_")[1].split(".")[0] + "   /   " + labels)
        ax.axis("off")
    crops = {item["file"]: item for item in QUAL["stitch"]}
    for ax, name in zip(
        axes[1], ["G_03_001.jpg", "K_00_001.jpg", "G_09_001.jpg"], strict=True
    ):
        item = crops[name]
        with Image.open(SAMPLES / name) as image:
            ax.imshow(image.convert("RGB"))
        ax.set_title(
            short(item["class"])
            + "\n→ "
            + short(item["predicted"])
            + (" *" if item["is_uncertain"] else ""),
            fontsize=7.5,
        )
        ax.axis("off")
    save(fig, "fig8_qualitative")


def tradeoff():
    fig, ax = plt.subplots(figsize=(3.5, 2.05), layout="constrained")
    for row, marker, position in zip(
        CMP, ["o", "s", "o"], [(9, -5), (7, -10), (-10, 9)], strict=True
    ):
        tag = row["run_id"].split("-")[1]
        x, y = row["val_cpu_median_ms"], row["val_map"]
        ax.scatter(
            x,
            y,
            s=row["onnx_bytes"] / 1e6 * 3,
            c=BLUE if marker == "o" else ORANGE,
            marker=marker,
            edgecolor=INK,
            linewidth=0.65,
            zorder=3,
        )
        ax.annotate(
            tag + f"  /  {row['side']} px",
            (x, y),
            xytext=position,
            textcoords="offset points",
            va="center",
            ha="left" if position[0] > 0 else "right",
            fontsize=7,
        )
    ax.margins(x=0.1, y=0.25)
    ax.set_xlabel("CPU median per forward pass (ms)")
    ax.set_ylabel("Validation mAP50–95")
    ax.grid(color="#d7e1e6", linewidth=0.55)
    save(fig, "fig9_tradeoff")


def screens():
    fig, axes = plt.subplots(1, 2, figsize=(7.05, 3.35), layout="constrained")
    for ax, name in zip(
        axes, ["inspect-1440x900.png", "stitch-inspect.png"], strict=True
    ):
        with Image.open(SCREENS / name) as image:
            ax.imshow(image.convert("RGB"), interpolation="none")
        ax.axis("off")
    save(fig, "fig10_app")


def operating():
    fig, (left, right) = plt.subplots(1, 2, figsize=(7.05, 1.95), layout="constrained")
    for field, color, ls in zip(
        ["precision", "recall", "f1"],
        [BLUE, ORANGE, TEAL],
        ["-", "--", "-."],
        strict=True,
    ):
        left.plot(
            [p["threshold"] for p in POSE["sweep"]],
            [p[field] for p in POSE["sweep"]],
            c=color,
            ls=ls,
            lw=1.2,
            label=field.title(),
        )
    left.axvline(POSE["threshold"], ls=":", color=INK, lw=1)
    left.set(xlabel="Validation confidence cutoff", ylabel="Pooled score")
    left.legend(
        loc="lower left", ncol=3, fontsize=6.7, columnspacing=0.7, handlelength=1.2
    )
    right.plot([0, 1], [0, 1], ls=":", lw=0.9, color=INK)
    right.plot(STC["roc"]["fpr"], STC["roc"]["tpr"], c=BLUE, lw=1.1)
    (tn, fp), (fn, tp) = PROOF["stitch"]["binary_confusion"]
    right.plot(fp / (fp + tn), tp / (tp + fn), "D", color=ORANGE, ms=4)
    right.set(xlabel="False-positive rate", ylabel="True-positive rate")
    for ax, title in zip(
        (left, right), ("Surface: validation", "Stitch: test ROC"), strict=True
    ):
        ax.set(xlim=(-0.01, 1.02), ylim=(-0.02, 1.04))
        ax.set_title(title, loc="left")
        ax.grid(color="#d7e1e6", linewidth=0.5)
    save(fig, "fig11_operating")


def main():
    plt.rcParams.update(
        {
            "font.size": 8,
            "axes.titlesize": 8.4,
            "axes.titleweight": "bold",
            "axes.labelsize": 7.8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.edgecolor": "#8098a6",
            "axes.linewidth": 0.55,
            "axes.axisbelow": True,
            "xtick.labelsize": 7,
            "ytick.labelsize": 7,
            "xtick.color": INK,
            "ytick.color": INK,
            "text.color": INK,
            "axes.labelcolor": INK,
            "legend.fontsize": 7,
            "legend.frameon": False,
            "pdf.fonttype": 42,
            "pdf.compression": 8,
        }
    )
    architecture()
    distributions()
    curves()
    confusion()
    scores()
    qualitative()
    tradeoff()
    screens()
    operating()
    print(f"Generated {len(SOURCES)} figures from frozen records and captures.")


if __name__ == "__main__":
    main()
