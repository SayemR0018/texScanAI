"""Generate all paper figures (vector PDF) from repository artifacts.

Run from the repository root:  python paper/figures/make_figures.py
All plotted numbers come from committed JSON/CSV artifacts; qualitative
panels draw boxes recorded in docs/results/qualitative_predictions.json and
docs/results/fabric_test_report.json onto images committed under
frontend/public/samples (BDFD9 images: CC BY 4.0, credited in captions).
"""
import csv
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Rectangle
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "docs" / "results"
SAMPLES = ROOT / "frontend" / "public" / "samples"
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update(
    {
        "font.size": 8,
        "axes.titlesize": 8,
        "axes.labelsize": 8,
        "legend.fontsize": 7,
        "xtick.labelsize": 7,
        "ytick.labelsize": 7,
        "figure.dpi": 150,
        "savefig.bbox": "tight",
        "pdf.fonttype": 42,
    }
)

# colorblind-safe palette (Okabe-Ito)
C = {
    "blue": "#0072B2",
    "orange": "#E69F00",
    "green": "#009E73",
    "pink": "#CC79A7",
    "sky": "#56B4E9",
    "verm": "#D55E00",
    "yellow": "#F0E442",
    "grey": "#666666",
}

FAB = json.loads((RESULTS / "fabric_test_report.json").read_text())
STC = json.loads((RESULTS / "stitch_test_report.json").read_text())
CMP = json.loads((RESULTS / "fabric_comparison.json").read_text())
FAUD = json.loads((RESULTS / "fabric_audit.json").read_text())
SAUD = json.loads((RESULTS / "stitch_audit.json").read_text())
QUAL = json.loads((RESULTS / "qualitative_predictions.json").read_text())
SPLITS = json.loads((ROOT / "ml/datasets/stitchingnet/splits.json").read_text())


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
    print("wrote", name)


# ---------------------------------------------------------------- fig 1: architecture
def fig_architecture():
    fig, ax = plt.subplots(figsize=(3.5, 2.5))
    ax.axis("off")

    def box(x, y, w, h, text, fc="#f4f4f4"):
        ax.add_patch(
            FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02", fc=fc, ec="black", lw=0.7)
        )
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=7)

    def arrow(x1, y1, x2, y2, label=""):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=10, lw=0.8))
        if label:
            ax.text((x1 + x2) / 2, (y1 + y2) / 2 + 0.06, label, ha="center", fontsize=6)

    box(0.02, 0.55, 0.30, 0.40, "Browser\nReact UI\n(static)", fc="#dbe9f4")
    box(0.05, 0.05, 0.24, 0.35, "IndexedDB\nlocal history\n(no upload)", fc="#eef2e2")
    box(0.40, 0.55, 0.28, 0.40, "FastAPI backend\nstateless, limits:\n10 MB, gate 2\nno image retention", fc="#f9e8d4")
    box(0.76, 0.68, 0.22, 0.27, "ONNX Runtime\nCPU (1 thread)", fc="#e6dff0")
    box(0.76, 0.36, 0.22, 0.24, "fabric.onnx\nYOLO26s 640", fc="#e6dff0")
    box(0.76, 0.04, 0.22, 0.24, "stitch.onnx\nEffNet-B0 224", fc="#e6dff0")
    arrow(0.32, 0.75, 0.40, 0.75, "JPEG/PNG/WebP\none request")
    arrow(0.68, 0.75, 0.76, 0.75)
    arrow(0.68, 0.65, 0.76, 0.48)
    arrow(0.68, 0.60, 0.76, 0.16)
    ax.text(0.5, 0.0, "Only inference results return to the browser; images are not stored server-side.",
            ha="center", fontsize=6, style="italic")
    ax.set_xlim(0, 1)
    ax.set_ylim(-0.05, 1)
    save(fig, "fig1_architecture.pdf")


# ---------------------------------------------------------------- fig 2: pipeline
def fig_pipeline():
    fig, ax = plt.subplots(figsize=(3.5, 1.9))
    ax.axis("off")
    stages = [
        ("Acquire\nBDFD9 v3 /\nStitchingNet", "#dbe9f4"),
        ("Audit\nhashes, groups,\nmetadata", "#dbe9f4"),
        ("Split\nofficial / grouped\nby fabric", "#eef2e2"),
        ("Train\nseeded, logged", "#f9e8d4"),
        ("Select on\nvalidation\nonly", "#f9e8d4"),
        ("Test once\nfrozen ckpt\n+ threshold", "#f6d9d4"),
        ("Export ONNX\n+ digest", "#e6dff0"),
        ("Parity test\nPyTorch vs\nONNX", "#e6dff0"),
        ("Serve\nstateless\nAPI + UI", "#e6dff0"),
    ]
    w = 0.105
    for i, (t, c) in enumerate(stages):
        x = 0.01 + i * (w + 0.005)
        ax.add_patch(FancyBboxPatch((x, 0.30), w, 0.55, boxstyle="round,pad=0.015", fc=c, ec="black", lw=0.7))
        ax.text(x + w / 2, 0.575, t, ha="center", va="center", fontsize=5.6)
        if i:
            ax.add_patch(FancyArrowPatch((x - 0.005, 0.575), (x, 0.575), arrowstyle="-|>", mutation_scale=8, lw=0.7))
    ax.text(0.5, 0.10, "Model selection and the operating threshold are frozen on validation before the single test evaluation.",
            ha="center", fontsize=6, style="italic")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    save(fig, "fig2_pipeline.pdf")


# ---------------------------------------------------------------- fig 3: fabric distribution
def fig_fabric_distribution():
    names = FAUD["names"] if isinstance(FAUD["names"], list) else list(FAUD["names"].values())
    inst = FAUD["instances_by_class"]
    x = np.arange(len(names))
    w = 0.27
    fig, ax = plt.subplots(figsize=(3.5, 2.2))
    for k, (split, color) in enumerate(
        [("train", C["blue"]), ("valid", C["orange"]), ("test", C["green"])]
    ):
        vals = [inst[split].get(n, 0) for n in names]
        ax.bar(x + (k - 1) * w, vals, w, label=f"{split} ({FAUD['split'][split]} imgs)", color=color)
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(" ", "\n") for n in names], fontsize=5.8)
    ax.set_ylabel("Annotated instances")
    ax.legend()
    save(fig, "fig3_fabric_distribution.pdf")


# ---------------------------------------------------------------- fig 4: stitch split design
def fig_stitch_split():
    fabrics = SPLITS["fabrics"]
    classes = SAUD["classes"]
    counts = SAUD["counts"]
    order = sorted(counts.keys())
    split_of = {f: s for s, fs in fabrics.items() for f in fs}
    cmap = {"train": C["blue"], "valid": C["orange"], "test": C["green"]}

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(3.5, 2.1), gridspec_kw={"width_ratios": [1, 1.4]})
    for i, f in enumerate(order):
        ax1.barh(i, 1, color=cmap[split_of[f]])
        ax1.text(0.5, i, f"Fabric {f}", ha="center", va="center", fontsize=6)
    ax1.invert_yaxis()
    ax1.set_yticks([])
    ax1.set_xticks([])
    ax1.set_title("Fabric-grouped split")
    for s, c in cmap.items():
        ax1.barh([], [], color=c, label=s)
    ax1.legend(loc="lower right", fontsize=6)

    mat = np.array([counts[f] for f in order]).T  # classes x fabrics
    ax2.imshow(mat, aspect="auto", cmap="Blues")
    ax2.set_xticks(range(len(order)))
    ax2.set_xticklabels(order, fontsize=6)
    ax2.set_yticks(range(len(classes)))
    ax2.set_yticklabels(classes, fontsize=5.4)
    ax2.set_title("Crops per class per fabric")
    fig.tight_layout()
    save(fig, "fig4_stitch_split.pdf")


# ---------------------------------------------------------------- fig 5: training curves
def fig_curves():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(3.5, 1.9))
    with open(RESULTS / "fabric-E1-seed0" / "results.csv") as f:
        rows = list(csv.DictReader(f))
    ep = [int(float(r["epoch"])) for r in rows]
    ax1.plot(ep, [float(r["metrics/mAP50-95(B)"]) for r in rows], color=C["blue"], label="val mAP$_{50:95}$")
    ax1.plot(ep, [float(r["metrics/mAP50(B)"]) for r in rows], color=C["orange"], label="val mAP$_{50}$")
    ax1.plot(ep, [float(r["train/box_loss"]) / max(float(r["train/box_loss"]) for r in rows) * 0.5 for r in rows],
             color=C["grey"], ls="--", lw=0.8, label="box loss (scaled)")
    ax1.axvline(136, color=C["verm"], ls=":", lw=0.9)
    ax1.text(138, 0.1, "best\nep. 136", fontsize=5.5, color=C["verm"])
    ax1.set_xlabel("epoch")
    ax1.set_ylabel("validation metric")
    ax1.set_title("Detector (E1, seed 0)")
    ax1.legend(fontsize=5.6, loc="lower right")

    with open(RESULTS / "stitch-b0-seed0" / "results.csv") as f:
        rows = list(csv.DictReader(f))
    ep = [int(float(r["epoch"])) for r in rows]
    ax2.plot(ep, [float(r["valid_macro_f1"]) for r in rows], color=C["blue"], label="valid macro-F1")
    ax2.plot(ep, [float(r["train_macro_f1"]) for r in rows], color=C["verm"], label="train macro-F1")
    ax2.axvline(23, color=C["green"], ls=":", lw=0.9)
    ax2.text(23.5, 0.35, "best\nep. 23", fontsize=5.5, color=C["green"])
    ax2.set_xlabel("epoch")
    ax2.set_title("Classifier (stitch-b0-seed0)")
    ax2.legend(fontsize=5.6)
    fig.tight_layout()
    save(fig, "fig5_curves.pdf")


# ---------------------------------------------------------------- fig 6: confusion matrices
def fig_confusion():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(6.8, 2.9))
    for ax, rep, title in (
        (ax1, FAB, "Fabric detector (test, 142 images)"),
        (ax2, STC, "Stitch classifier (test, 2,581 crops)"),
    ):
        labels = rep["confusion"]["labels"]
        counts = np.array(rep["confusion"]["counts"], dtype=float)
        rowsum = counts.sum(axis=1, keepdims=True)
        norm = np.divide(counts, rowsum, out=np.zeros_like(counts), where=rowsum > 0)
        im = ax.imshow(norm, cmap="Blues", vmin=0, vmax=1)
        ax.set_xticks(range(len(labels)))
        ax.set_yticks(range(len(labels)))
        short = [l.replace("Horizontal ", "H.").replace("Vertical ", "V.").replace("LineMark", "LM") for l in labels]
        ax.set_xticklabels(short, rotation=45, ha="right", fontsize=5.4)
        ax.set_yticklabels(short, fontsize=5.4)
        for i in range(len(labels)):
            for j in range(len(labels)):
                if counts[i, j] > 0:
                    ax.text(j, i, f"{norm[i,j]:.2f}", ha="center", va="center", fontsize=4.6,
                            color="white" if norm[i, j] > 0.55 else "black")
        ax.set_title(title, fontsize=7)
        fig.colorbar(im, ax=ax, fraction=0.046)
    fig.tight_layout()
    save(fig, "fig6_confusion.pdf")


# ---------------------------------------------------------------- fig 7: per-class AP bars + PR
def fig_perclass():
    labels = FAB["confusion"]["labels"][:-1]
    ap50 = [FAB["per_class"][n]["ap50"] for n in labels]
    ap95 = [FAB["per_class"][n]["ap50_95"] for n in labels]
    lo50 = [ap50[i] - FAB["ci"]["per_class"][i]["ap50"][0] for i in range(len(labels))]
    hi50 = [FAB["ci"]["per_class"][i]["ap50"][1] - ap50[i] for i in range(len(labels))]
    lo95 = [ap95[i] - FAB["ci"]["per_class"][i]["ap50_95"][0] for i in range(len(labels))]
    hi95 = [FAB["ci"]["per_class"][i]["ap50_95"][1] - ap95[i] for i in range(len(labels))]

    x = np.arange(len(labels))
    fig, ax = plt.subplots(figsize=(3.5, 2.3))
    w = 0.38
    ax.bar(x - w / 2, ap50, w, yerr=[lo50, hi50], color=C["blue"], capsize=2, error_kw={"lw": 0.7},
           label="AP$_{50}$")
    ax.bar(x + w / 2, ap95, w, yerr=[lo95, hi95], color=C["orange"], capsize=2, error_kw={"lw": 0.7},
           label="AP$_{50:95}$")
    ax.axhline(FAB["map50"], color=C["blue"], ls=":", lw=0.8)
    ax.axhline(FAB["map50_95"], color=C["orange"], ls=":", lw=0.8)
    ax.set_xticks(x)
    ax.set_xticklabels([n.replace(" ", "\n") for n in labels], fontsize=5.4)
    ax.set_ylabel("Average precision")
    ax.set_ylim(0, 1.05)
    ax.legend()
    save(fig, "fig7_perclass_ap.pdf")


# ---------------------------------------------------------------- fig 8: qualitative
def _draw_boxes(ax, w, h, gts, preds, threshold):
    for g in gts:
        cx, cy, bw, bh = g["box"]
        x0 = (cx - bw / 2) * w
        y0 = (cy - bh / 2) * h
        ax.add_patch(Rectangle((x0, y0), bw * w, bh * h, fill=False, ec=C["green"], lw=1.2))
        ax.text(x0, y0 - 1, g["class"], fontsize=4.6, color="white",
                bbox=dict(fc=C["green"], ec="none", pad=0.5))
    for p in preds:
        x0, y0, x1, y1 = [v * s for v, s in zip(p["box_xyxy_norm"], (w, h, w, h))]
        style = "-" if p["confidence"] >= threshold else ":"
        color = C["verm"] if p["confidence"] >= threshold else C["grey"]
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fill=False, ec=color, lw=1.1, ls=style))
        ax.text(x0, y1 + 1, f"{p['class']} {p['confidence']:.2f}", fontsize=4.4, color="white",
                bbox=dict(fc=color, ec="none", pad=0.5))


def fig_qualitative():
    fabric_items = QUAL["fabric"][:4] + QUAL["fabric"][4:6]
    stitch_items = QUAL["stitch"]
    n_f = len(fabric_items)
    fig, axes = plt.subplots(2, n_f, figsize=(6.9, 4.6))
    thr = fabric_items[0]["display_threshold"]
    for j, item in enumerate(fabric_items):
        ax = axes[0, j]
        im = Image.open(SAMPLES / item["file"]).convert("RGB")
        ax.imshow(im)
        _draw_boxes(ax, im.width, im.height, item["ground_truth"], item["predictions"], thr)
        ax.set_title(item["file"].replace("BDFD9_", ""), fontsize=6)
        ax.axis("off")
    for j, item in enumerate(stitch_items):
        ax = axes[1, j]
        im = Image.open(SAMPLES / item["file"]).convert("RGB")
        ax.imshow(im)
        gt = item["ground_truth"].split("/")[-1].split(". ", 1)[-1]
        pred = item["predicted"]
        ok = gt.lower() == pred.lower()
        ax.set_title(f"GT {gt}\n$\\to$ {pred} {item['top_k'][0]['probability']:.2f}",
                     fontsize=5.0, color=(C["green"] if ok else C["verm"]))
        ax.axis("off")
    axes[0, 0].set_ylabel("detector", fontsize=7)
    axes[1, 0].set_ylabel("classifier", fontsize=7)
    fig.tight_layout()
    save(fig, "fig8_qualitative.pdf")


# ---------------------------------------------------------------- fig 9: trade-off
def fig_tradeoff():
    fig, ax = plt.subplots(figsize=(3.3, 2.3))
    for cand in CMP["candidates"]:
        tag = cand["run_id"].replace("fabric-", "").replace("-seed0", "")
        ax.scatter(
            cand["val_cpu_median_ms"],
            cand["val_map"],
            s=cand["parameters_before_export"] / 1e5,
            alpha=0.75,
        )
        ax.annotate(
            f"{tag}\n{cand['parameters_before_export']/1e6:.1f}M",
            (cand["val_cpu_median_ms"], cand["val_map"]),
            textcoords="offset points",
            xytext=(6, -12),
            fontsize=6,
        )
    ax.set_xscale("log")
    ax.set_xlabel("CPU forward latency, median (ms, val. images)")
    ax.set_ylabel("val mAP$_{50:95}$")
    ax.set_title("Size / speed / accuracy trade-off")
    save(fig, "fig9_tradeoff.pdf")


fig_architecture()
fig_pipeline()
fig_fabric_distribution()
fig_stitch_split()
fig_curves()
fig_confusion()
fig_perclass()
fig_qualitative()
fig_tradeoff()
print("figures done")
