"""Render the paper tables and prose numbers, retaining the source of every row."""

import json
import re
import statistics
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

import yaml

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
RESULTS = ROOT / "docs/results"
F = "fabric_test_report.json"
S = "stitch_test_report.json"
FA = "fabric_audit.json"
SA = "stitch_audit.json"
COMPARE = "fabric_comparison.json"
REPLAY = "independent_replay.json"
MEMORY = "runtime_memory.json"
HTTP = "local_http.json"
PARITY = "parity.json"
VAL = "fabric_operating_point.json"
SV = "stitch_operating_point.json"
QUAL = "qualitative_predictions.json"
PROTOCOL = "docs/FABRIC_PROTOCOL.md; ml/evaluation/detection.py"


def load(filename):
    return json.loads((RESULTS / filename).read_text(encoding="utf-8"))


def freeze():
    return subprocess.check_output(
        ["git", "rev-parse", "--verify", "refs/tags/results-freeze^{commit}"],
        cwd=ROOT,
        text=True,
    ).strip()


def fmt(x):
    return f"{x:.4f}"


def interval(pair, precision=4):
    return "[" + ", ".join(f"{x:.{precision}f}" for x in pair) + "]"


def extract(path, pattern):
    text = (ROOT / path).read_text(encoding="utf-8")
    matches = re.findall(pattern, text)
    if len(matches) != 1:
        raise ValueError(f"Ambiguous evidence: {path} / {pattern}")
    return matches[0]


def sample_iou(item, label):
    """Compare a specified annotation with the unique displayed box of that label."""
    (gt,) = [x["box"] for x in item["ground_truth"] if x["class"] == label]
    (pred,) = [
        x
        for x in item["predictions"]
        if x["class"] == label and x["confidence"] >= item["display_threshold"]
    ]
    x, y, w, h = gt
    l, t, r, b = pred["box_xyxy_norm"]
    iw = max(0, min(r, x + w / 2) - max(l, x - w / 2))
    ih = max(0, min(b, y + h / 2) - max(t, y - h / 2))
    return iw * ih / (w * h + (r - l) * (b - t) - iw * ih)


@dataclass
class Publication:
    numbers: dict = field(default_factory=dict)
    tables: dict = field(default_factory=dict)
    rows: dict = field(default_factory=dict)

    def add(self, name, value, source):
        if not name.isalpha() or not source or name in self.numbers:
            raise ValueError(name)
        self.numbers[name] = str(value), source

    def table(self, name, alignment, headings, data, *, separate=()):
        filename = "tab_" + name + ".tex"
        lines = [
            r"\begin{tabular}{" + alignment + "}",
            r"\toprule",
            headings + r" \\",
            r"\midrule",
        ]
        for i, (cells, source) in enumerate(data):
            if i in separate:
                lines.append(r"\midrule")
            if not source or len(cells) != headings.count("&") + 1:
                raise ValueError((name, cells))
            row = " & ".join(map(str, cells))
            lines.append(row + r" \\")
            self.rows[f"{filename}:{len(lines)}"] = row, source
        self.tables[filename] = "\n".join(
            [*lines, r"\bottomrule", r"\end{tabular}", ""]
        )

    def outputs(self):
        macros = "".join(
            rf"\newcommand{{\Num{k}}}{{{value}}}" + "\n"
            for k, (value, _) in sorted(self.numbers.items())
        )
        return {"macros.tex": macros, **self.tables}


def render():
    pub = Publication()
    m = pub.add
    f, s, fa, sa = map(load, (F, S, FA, SA))
    replay, val, sv = map(load, (REPLAY, VAL, SV))
    candidates = load(COMPARE)["candidates"]
    top, small, large = candidates
    frun = f["run_id"] + "/args.yaml"
    args = yaml.safe_load((RESULTS / frun).read_text(encoding="utf-8"))
    srun = s["run_id"] + "/run.json"
    train = load(srun)
    restart = "fabric-E1-seed1-restart/run.json"
    repeat = load(restart)
    runs = [load(p.relative_to(RESULTS)) for p in sorted(RESULTS.glob("*/run.json"))]
    memory, http, parity = map(load, (MEMORY, HTTP, PARITY))
    m("PaperCommit", freeze()[:12], "git rev-parse refs/tags/results-freeze^{commit}")
    m("FabTotal", f"{sum(fa['split'].values()):,}", FA + " sum(split)")
    m("FabAllBoxes", f"{fa['instances']:,}", FA + " instances")
    m("FabClasses", len(fa["names"]), FA + " len(names)")
    m("FabGroups", f"{fa['groups']:,}", FA + " groups")
    m("FabBackground", len(fa["background"]), FA + " len(background)")
    m(
        "FabNear",
        len(fa["cross_split_phash_distance_le_4"]),
        FA + " len(cross_split_phash_distance_le_4)",
    )
    m("FabImages", f["images"], F + " images")
    m("FabInstances", f["instances"], F + " instances")
    m("StkImages", f"{s['images']:,}", S + " images")
    m("StkTotal", f"{sa['images_total']:,}", SA + " images_total")
    m("StkClasses", len(sa["classes"]), SA + " len(classes)")
    for tag, split in [("Train", "train"), ("Valid", "valid"), ("Test", "test")]:
        m("Fab" + tag, fa["split"][split], FA + " split." + split)
        m("Stk" + tag, f"{sa['images'][split]:,}", SA + " images." + split)
        m("Codes" + tag, ", ".join(sa["fabrics"][split]), SA + " fabrics." + split)
    m("CiResamples", f"{replay['resamples']:,}", REPLAY + " resamples")
    m("CiSeed", replay["seed"], REPLAY + " seed")
    m("CiLevel", f"{replay['level'] * 100:g}\\%", REPLAY + " level x 100")
    for name, key in [
        ("FabMapFifty", "map50"),
        ("FabMap", "map50_95"),
        ("FabPrec", "precision"),
        ("FabRec", "recall"),
        ("FabFone", "f1"),
    ]:
        m(name, fmt(f[key]), F + " " + key)
        if key.startswith("map"):
            m(
                name + "CI",
                interval(f["ci"]["macro"][key[1:]]),
                F + " ci.macro." + key[1:],
            )
    for key in ("tp", "fp", "fn"):
        m("Fab" + key.title(), f[key], F + " " + key)
    m("FabRecallGrid", len(f["recall_grid"]), F + " len(recall_grid)")
    start, stop, count = extract(
        "ml/evaluation/detection.py", r"IOUS = np.linspace\(([\d.]+), ([\d.]+), (\d+)\)"
    )
    m("IouStart", f"{float(start):.2f}", PROTOCOL + " IOUS first")
    m("IouEnd", stop, PROTOCOL + " IOUS last")
    m(
        "IouStep",
        f"{(float(stop) - float(start)) / (int(count) - 1):.2f}",
        PROTOCOL + " IOUS spacing",
    )
    quantile = extract(
        "ml/evaluation/evaluate_stitch.py", r"np.quantile\(p.max\(axis=1\), ([\d.]+)\)"
    )
    m(
        "Quantile",
        f"{float(quantile) * 100:g}",
        "ml/evaluation/evaluate_stitch.py freeze quantile x 100",
    )
    m(
        "Upload",
        extract("backend/app/main.py", r"max_upload_mb: int = Field\(default=(\d+)"),
        "backend/app/main.py max_upload_mb in MiB",
    )
    m(
        "Gate",
        extract("backend/app/main.py", r"asyncio.Semaphore\((\d+)\)"),
        "backend/app/main.py semaphore",
    )
    m(
        "FabMacro",
        fmt(replay["fabric"]["macro_precision_recall_f1"][2]),
        REPLAY + " fabric.macro_precision_recall_f1[2]",
    )
    for name, key in [
        ("Thresh", "threshold"),
        ("Floor", "conf_floor"),
        ("ApFloor", "ap_floor"),
    ]:
        m(
            "Fab" + name,
            f"{f[key]:.3f}" if key == "ap_floor" else f"{f[key]:.2f}",
            F + " " + key,
        )
    m("Sweep", len(val["sweep"]), VAL + " len(sweep)")
    m("ValFone", fmt(val["f1"]), VAL + " f1")
    m("MaxDet", top["output_shape"][1], COMPARE + " candidates[0].output_shape[1]")
    m("FabSide", args["imgsz"], frun + " imgsz")
    m("Seed", top["seed"], COMPARE + " candidates[0].seed")
    m("Best", top["best_epoch"], COMPARE + " candidates[0].best_epoch")
    m("SeedRestart", f"{repeat['val_map']:.5f}", restart + " val_map")
    m("SeedRestartEpoch", repeat["best_epoch"], restart + " best_epoch")
    m(
        "Gap",
        f"{top['val_map'] - small['val_map']:.5f}",
        COMPARE + " candidates[0] minus [1], val_map",
    )
    m(
        "Ratio",
        f"{top['val_cpu_median_ms'] / small['val_cpu_median_ms']:.2f}",
        COMPARE + " candidates[0] / [1], val_cpu_median_ms",
    )
    m("LargeSide", large["side"], COMPARE + " candidates[2].side")
    m("ProfileCount", top["profile_count"], COMPARE + " candidates[0].profile_count")
    m("Completed", len(runs), "*/run.json count (includes benchmark and restart)")
    m(
        "Hours",
        f"{sum(x['wall_s'] for x in runs) / 3600:.3f}",
        "*/run.json sum(wall_s) / 3600; completed runs",
    )
    for tag, pattern in [
        ("First", r"last completed epoch (\d+)"),
        ("Second", r"seed-two CSV stops at epoch (\d+)"),
    ]:
        m(
            "Stopped" + tag,
            extract("docs/EXPERIMENT_LOG.md", pattern),
            "docs/EXPERIMENT_LOG.md interrupted detector " + tag,
        )
    hw = load("../hardware.json")
    m("Cpu", hw["cpu"].split(" with")[0], "docs/hardware.json cpu")
    m("Gpu", hw["gpu"].split(",")[0], "docs/hardware.json gpu")
    m("Torch", train["torch"], srun + " torch")
    m("Ort", replay["onnxruntime"], REPLAY + " onnxruntime")
    m(
        "Ultra",
        extract("requirements-ml.txt", r"(?m)^ultralytics==([\d.]+)$"),
        "requirements-ml.txt ultralytics",
    )
    m("HoleFp", f["per_class"]["Hole"]["fp"], F + " per_class.Hole.fp")
    m("HoleMiss", f["per_class"]["Hole"]["fn"], F + " per_class.Hole.fn")
    m("YarnFp", f["per_class"]["Yarn Dust"]["fp"], F + " per_class.Yarn Dust.fp")
    m(
        "VerticalFp",
        f["per_class"]["Vertical LineMark"]["fp"],
        F + " per_class.Vertical LineMark.fp",
    )
    m(
        "YarnPrec",
        fmt(f["per_class"]["Yarn Dust"]["precision"]),
        F + " per_class.Yarn Dust.precision",
    )
    m(
        "Tiny",
        next(iter(f["recall_by_area"]))[1:].replace("%", r"\%"),
        F + " recall_by_area first upper bound",
    )
    for key in ("recalled", "support"):
        m(
            "Tiny" + key.title(),
            f["recall_by_area"]["<0.1%"][key],
            F + " recall_by_area.<0.1%." + key,
        )
    demo = {item["file"]: item for item in load(QUAL)["fabric"]}
    m(
        "HoleOverlap",
        fmt(sample_iou(demo["BDFD9_0339.webp"], "Hole")),
        QUAL + " BDFD9_0339.webp Hole, intersection / union on normalized coordinates",
    )
    m(
        "SetupScore",
        fmt(demo["BDFD9_1047.jpg"]["predictions"][0]["confidence"]),
        QUAL + " BDFD9_1047.jpg predictions[0].confidence",
    )
    for name, key in [
        ("Acc", "accuracy"),
        ("Fone", "macro_f1"),
        ("Ece", "ece"),
        ("Cover", "coverage"),
        ("Retain", "retained_accuracy"),
    ]:
        m("Stk" + name, fmt(s[key]), S + " " + key)
        if key in s["ci"]:
            m("Stk" + name + "CI", interval(s["ci"][key]), S + " ci." + key)
    m(
        "StkMajority",
        fmt(s["majority_baseline"]["accuracy"]),
        S + " majority_baseline.accuracy",
    )
    m("StkBins", s["ece_bins"], S + " ece_bins")
    m("StkThresh", f"{s['threshold']:.6f}", S + " threshold (rounded for display only)")
    m("StkValCover", fmt(sv["coverage"]), SV + " coverage")
    m("StkValRetain", fmt(sv["accuracy_when_retained"]), SV + " accuracy_when_retained")
    m(
        "StkNormal",
        int(s["per_class"]["Normal"]["support"]),
        S + " per_class.Normal.support",
    )
    m("StkCorrect", s["confusion"]["counts"][0][0], S + " confusion.counts[0][0]")
    m("StkRetained", f"{replay['stitch']['retained']:,}", REPLAY + " stitch.retained")
    m("StkValFone", fmt(train["val_macro_f1"]), srun + " val_macro_f1")
    m("StkEpochs", train["epochs"], srun + " epochs")
    m("StkBest", train["best_epoch"], srun + " best_epoch")
    m("StkSide", train["input_size"], srun + " input_size")
    m("BinAuc", fmt(s["binary"]["auroc"]), S + " binary.auroc")
    m("BinRec", fmt(s["binary"]["recall"]), S + " binary.recall")
    m("BinThresh", s["binary"]["threshold"], S + " binary.threshold")
    for key, i, j in [("Fp", 0, 1), ("Fn", 1, 0), ("Tp", 1, 1)]:
        m(
            "Bin" + key,
            f"{replay['stitch']['binary_confusion'][i][j]:,}",
            REPLAY + f" stitch.binary_confusion[{i}][{j}]",
        )
    m(
        "BinPrevalence",
        fmt(s["binary"]["support"] / s["images"]),
        S + " binary.support / images",
    )
    m(
        "StkCommon",
        s["confusion"]["counts"][0][-1],
        S + " confusion.counts[Normal][Overlapped stitch]",
    )
    m(
        "StkSag",
        s["confusion"]["counts"][0][5],
        S + " confusion.counts[Normal][Thread sagging]",
    )
    for name, key in [
        ("Warmup", "warmup"),
        ("Forwards", "calls"),
        ("Threads", "threads"),
    ]:
        a, b = memory["fabric"][key], memory["stitch"][key]
        if a != b:
            raise ValueError(key)
        m(name, a, MEMORY + " both modules." + key)
    m("ProfileFiles", len(memory["fabric"]["files"]), MEMORY + " fabric len(files)")
    m("HttpUploads", len(http["comparisons"]), HTTP + " len(comparisons)")
    for name, key in [
        ("Warm", "warm_fabric_ms"),
        ("Fresh", "isolated_process_first_fabric_ms"),
    ]:
        series = http[key]
        m(name + "N", len(series), HTTP + " len(" + key + ")")
        m(
            name + "Med",
            f"{statistics.median(series):.1f}",
            HTTP + " median(" + key + ")",
        )
        m(
            name + "Tail",
            f"{statistics.quantiles(series, n=100, method='inclusive')[94]:.1f}",
            HTTP + " linear p95(" + key + ")",
        )
    for tag, mod, key in [
        ("Images", "fabric", "samples"),
        ("Boxes", "fabric", "matched"),
        ("Crops", "stitch", "samples"),
        ("Decisions", "stitch", "decision_disagreements"),
    ]:
        m("Parity" + tag, parity[mod][key], PARITY + " " + mod + "." + key)
    m(
        "ParityFailures",
        len(parity["stitch"]["strict_failures"]),
        PARITY + " len(stitch.strict_failures)",
    )
    m(
        "ParityDelta",
        f"{parity['stitch']['max_absolute_delta']:.8f}",
        PARITY + " stitch.max_absolute_delta",
    )
    for tag, key in [("Rel", "rtol"), ("Abs", "atol")]:
        m("Parity" + tag, f"{parity['stitch'][key]:.5f}", PARITY + " stitch." + key)
    for tag, pattern in [
        ("Overlap", r"overlap > ([\d.]+)"),
        ("Delta", r"delta < ([\d.]+)"),
    ]:
        path = "backend/tests/test_fabric_parity.py"
        m("Min" + tag, extract(path, pattern), path + " allowed")

    splits = ("train", "valid", "test")
    data = []
    for name in fa["names"]:
        counts = [fa["instances_by_class"][sp][name] for sp in splits]
        data.append(
            (
                [name, *counts, sum(counts)],
                FA + " instances_by_class.*." + name + "; sum",
            )
        )
    counts = [sum(fa["instances_by_class"][sp].values()) for sp in splits]
    data.append(
        (
            ["Boxes", *counts, fa["instances"]],
            FA + " sum(instances_by_class) and instances",
        )
    )
    data.append(
        (
            ["Frames", *[fa["split"][sp] for sp in splits], sum(fa["split"].values())],
            FA + " split and sum",
        )
    )
    pub.table(
        "fabric_dataset",
        "lrrrr",
        "Label & Train & Val. & Test & All",
        data,
        separate=[len(fa["names"])],
    )
    data = [
        (
            [name, *[sa["split_counts"][sp][i] for sp in splits]],
            SA + f" split_counts.*[{i}]",
        )
        for i, name in enumerate(sa["classes"])
    ]
    data.append((["Crops", *[sa["images"][sp] for sp in splits]], SA + " images"))
    pub.table(
        "stitch_dataset",
        "lrrr",
        "Label & Train & Val. & Test",
        data,
        separate=[len(sa["classes"])],
    )
    data = []
    for i, row in enumerate(candidates):
        folder = row["run_id"] + "/args.yaml"
        conf = yaml.safe_load((RESULTS / folder).read_text(encoding="utf8"))
        model = (
            conf["model"]
            .replace("\\", "/")
            .split("/")[-1]
            .split(".")[0]
            .replace("yolo", "YOLO")
        )
        data.append(
            (
                [
                    model,
                    row["side"],
                    conf["batch"],
                    row["epochs"],
                    row["best_epoch"],
                    f"{row['val_map50']:.5f}",
                    f"{row['val_map']:.5f}",
                    f"{row['parameters_before_export'] / 1e6:.2f}",
                    f"{row['onnx_bytes'] / 1e6:.2f}",
                    f"{row['val_cpu_median_ms']:.1f}",
                    f"{row['val_cpu_p95_ms']:.1f}",
                ],
                COMPARE
                + f" candidates[{i}] side, epochs, best_epoch, val_map50, val_map, parameters_before_export / 1e6, onnx_bytes / 1e6, val_cpu_median_ms, val_cpu_p95_ms; "
                + folder
                + " model, batch",
            )
        )
    pub.table(
        "comparison",
        "lrrrrrrrrrr",
        r"Model & Side & Batch & Epochs & Best & \mAPE & \mAPA & Params (M) & MB & Median & p95",
        data,
    )
    data = []
    for i, (name, c) in enumerate(f["per_class"].items()):
        ci = f["ci"]["per_class"][i]
        data.append(
            (
                [
                    name,
                    c["support"],
                    fmt(c["ap50"]),
                    interval(ci["ap50"]),
                    fmt(c["ap50_95"]),
                    interval(ci["ap50_95"]),
                    fmt(c["precision"]),
                    fmt(c["recall"]),
                    fmt(c["f1"]),
                ],
                F
                + f" per_class.{name}: support, ap50, ap50_95, precision, recall, f1; ci.per_class[{i}]",
            )
        )
    ci = f["ci"]["macro"]
    data.append(
        (
            [
                "Macro",
                f["instances"],
                fmt(f["map50"]),
                interval(ci["ap50"]),
                fmt(f["map50_95"]),
                interval(ci["ap50_95"]),
                *map(fmt, replay["fabric"]["macro_precision_recall_f1"]),
            ],
            F
            + " instances, map50, map50_95, ci.macro; "
            + REPLAY
            + " fabric.macro_precision_recall_f1",
        )
    )
    pub.table(
        "detector_main",
        "lrrrrrrrr",
        r"Label & Boxes & \APE & CI & \APA & CI & P & R & \Fscore",
        data,
        separate=[len(f["per_class"])],
    )
    data = []
    for name, row in s["per_class"].items():
        data.append(
            (
                [
                    name,
                    int(row["support"]),
                    *[f"{row[k]:.3f}" for k in ("precision", "recall", "f1-score")],
                    interval(replay["stitch"]["per_class_f1_ci"][name], 3),
                ],
                S
                + " per_class."
                + name
                + " support, precision, recall, f1-score; "
                + REPLAY
                + " stitch.per_class_f1_ci."
                + name,
            )
        )
    pub.table(
        "stitch_perclass", "lrrrrr", r"Label & Crops & P & R & \Fscore & CI", data
    )
    data = [
        (
            ["Accuracy", fmt(s["accuracy"]) + " " + interval(s["ci"]["accuracy"])],
            S + " accuracy and ci.accuracy",
        ),
        (
            [
                r"Macro \Fscore",
                fmt(s["macro_f1"]) + " " + interval(s["ci"]["macro_f1"]),
            ],
            S + " macro_f1 and ci.macro_f1",
        ),
        (
            ["Always Normal accuracy", fmt(s["majority_baseline"]["accuracy"])],
            S + " majority_baseline.accuracy",
        ),
        (
            [
                r"Defect P / R / \Fscore",
                " / ".join(
                    fmt(s["binary"][k]) for k in ("precision", "recall", "f1-score")
                ),
            ],
            S + " binary precision, recall, f1-score",
        ),
        (["Defect AUROC", fmt(s["binary"]["auroc"])], S + " binary.auroc"),
        (["Top-label ECE", fmt(s["ece"])], S + " ece"),
        (
            [
                "Coverage / retained accuracy",
                fmt(s["coverage"]) + " / " + fmt(s["retained_accuracy"]),
            ],
            S + " coverage, retained_accuracy",
        ),
    ]
    pub.table("stitch_agg", "lr", "Outcome & Estimate", data)
    data = []
    for site, row in f["breakdown"]["factory_id"].items():
        names = (
            ", ".join(row["represented_classes"])
            .replace("Horizontal LineMark", "H-LM")
            .replace("Vertical LineMark", "V-LM")
        )
        data.append(
            (
                [
                    site,
                    row["images"],
                    row["instances"],
                    names,
                    fmt(row["map50"]),
                    fmt(row["map50_95"]),
                    fmt(row["f1"]),
                ],
                F
                + " breakdown.factory_id."
                + site
                + " images, instances, represented_classes, map50, map50_95, f1",
            )
        )
    pub.table(
        "factory",
        "lrrlrrr",
        r"Site & Frames & Boxes & Labels present & \mAPE & \mAPA & Pooled \Fscore",
        data,
    )
    data = []
    for name, row in f["recall_by_area"].items():
        label = (
            "$"
            + name.replace("%", r"\%")
            .replace(" to ", r"\ \mathrm{to}\ ")
            .replace(">=", r"\geq ")
            + "$"
        )
        data.append(
            (
                [label, row["support"], row["recalled"], fmt(row["recall"])],
                F + " recall_by_area." + name + " support, recalled, recall",
            )
        )
    pub.table("area_recall", "lrrr", "Box area / frame & Boxes & Hits & Recall", data)
    data = [
        (
            ["Parameters", f"{f['parameters']:,}", f"{s['parameters']:,}"],
            F + " and " + S + " parameters",
        ),
        (
            [
                "Graph (MB)",
                f"{f['model_bytes'] / 1e6:.2f}",
                f"{s['model_bytes'] / 1e6:.2f}",
            ],
            F + " and " + S + " model_bytes / 1e6",
        ),
    ]
    for label, key in [
        ("Load (ms)", "load_ms"),
        ("Warm median (ms)", "median_ms"),
        ("Warm p95 (ms)", "p95_ms"),
        ("Peak working set (MiB)", "rss_peak_mib"),
    ]:
        data.append(
            (
                [label, *[f"{memory[mod][key]:.1f}" for mod in ("fabric", "stitch")]],
                MEMORY + " fabric, stitch: " + key,
            )
        )
    data.append(
        (
            [
                "Test median / p95 (ms)",
                *[
                    f"{r['latency']['median_ms']:.1f} / {r['latency']['p95_ms']:.1f}"
                    for r in (f, s)
                ],
            ],
            F + " and " + S + " latency median_ms / p95_ms",
        )
    )
    pub.table("serving", "lrr", "Quantity & Surface & Stitch", data, separate=[2, 6])
    data = []

    def config(label, keys):
        data.append(
            (
                [label, " / ".join(str(args[k]) for k in keys)],
                frun + " " + ", ".join(keys),
            )
        )

    config("Side, batch, workers", ["imgsz", "batch", "workers"])
    config("Epoch cap, patience, seed", ["epochs", "patience", "seed"])
    lr = extract("docs/EVALUATION_REPORT.md", r"initial rate (0\.\d+)")
    data.append(
        (
            ["Resolved optimizer, rate", "AdamW / " + lr],
            "docs/EVALUATION_REPORT.md B (resolved, not YAML lr0)",
        )
    )
    config("HSV", ["hsv_h", "hsv_s", "hsv_v"])
    config("Flip LR, UD", ["fliplr", "flipud"])
    config("Translation, scale", ["translate", "scale"])
    config("Mosaic, close", ["mosaic", "close_mosaic"])
    config("Degrees, shear, perspective", ["degrees", "shear", "perspective"])
    config("Mixup, CutMix, copy-paste", ["mixup", "cutmix", "copy_paste"])
    split = len(data)
    data.append(
        (
            [
                "Side, batch, workers",
                " / ".join(str(train[k]) for k in ("input_size", "batch", "workers")),
            ],
            srun + " input_size, batch, workers",
        )
    )
    for phase, epochs, rate in train["phases"]:
        data.append(
            (
                [phase.title() + " cap, initial rate", f"{epochs} / {rate:g}"],
                srun + " phases." + phase,
            )
        )
    data.append(
        (
            [
                "Weight decay, smoothing",
                f"{train['weight_decay']:g} / {train['label_smoothing']:g}",
            ],
            srun + " weight_decay, label_smoothing",
        )
    )
    data.append(
        (
            ["Patience, seed", f"{train['patience']} / {train['seed']}"],
            srun + " patience, seed",
        )
    )
    data.append(
        (
            [
                "Flip LR, UD; brightness, contrast",
                " / ".join(
                    str(train["augmentation"][k])
                    for k in (
                        "horizontal_flip",
                        "vertical_flip",
                        "brightness",
                        "contrast",
                    )
                ),
            ],
            srun + " augmentation",
        )
    )
    pub.table("hyperparams", "ll", "Setting & Value", data, separate=[split])
    return pub


if __name__ == "__main__":
    publication = render()
    for name, text in publication.outputs().items():
        (OUT / name).write_text(text, encoding="utf-8", newline="\n")
    print(
        f"{len(publication.tables)} tables, {len(publication.rows)} traced rows, {len(publication.numbers)} macros"
    )
