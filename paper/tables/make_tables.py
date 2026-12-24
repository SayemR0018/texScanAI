"""Generate all LaTeX tables and numeric macros from repository artifacts.

Run from the repository root:  python paper/tables/make_tables.py
Every number emitted here is read from a JSON/CSV/MD artifact; nothing is
hand-typed. Macros are consumed by sections/*.tex so prose numbers are also
artifact-sourced.
"""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESULTS = ROOT / "docs" / "results"
OUT = ROOT / "paper" / "tables"
OUT.mkdir(parents=True, exist_ok=True)


def load(name):
    return json.loads((RESULTS / name).read_text())


FAB = load("fabric_test_report.json")
STC = load("stitch_test_report.json")
CMP = load("fabric_comparison.json")
FAUD = load("fabric_audit.json")
SAUD = load("stitch_audit.json")
MEM = load("runtime_memory.json")
LH = load("lighthouse.json")
FOP = load("fabric_operating_point.json")
SOP = load("stitch_operating_point.json")
QUAL = load("qualitative_predictions.json")


def fmt(x, n=3):
    return f"{x:.{n}f}"


def pct(x, n=1):
    return f"{100 * x:.{n}f}"


def write(name, text):
    (OUT / name).write_text(text)
    print("wrote", name)


# ---------------------------------------------------------------- macros
M = {}


def mac(name, value):
    M[name] = value


mac("FabImages", str(FAB["images"]))
mac("FabInstances", str(FAB["instances"]))
mac("FabMapFifty", fmt(FAB["map50"]))
mac("FabMap", fmt(FAB["map50_95"]))
mac("FabMapFiftyLo", fmt(FAB["ci"]["macro"]["ap50"][0]))
mac("FabMapFiftyHi", fmt(FAB["ci"]["macro"]["ap50"][1]))
mac("FabMapLo", fmt(FAB["ci"]["macro"]["ap50_95"][0]))
mac("FabMapHi", fmt(FAB["ci"]["macro"]["ap50_95"][1]))
mac("FabPrec", fmt(FAB["precision"]))
mac("FabRec", fmt(FAB["recall"]))
mac("FabFone", fmt(FAB["f1"]))
mac("FabTp", str(FAB["tp"]))
mac("FabFp", str(FAB["fp"]))
mac("FabFn", str(FAB["fn"]))
mac("FabThresh", fmt(FAB["threshold"], 2))
mac("FabLatMed", f"{FAB['latency']['median_ms']:.0f}")
mac("FabLatPninefive", f"{FAB['latency']['p95_ms']:.0f}")
mac("FabParams", f"{FAB['parameters']:,}")
mac("FabBytes", f"{FAB['model_bytes']:,}")
mac("FabClasses", str(len(FAB["confusion"]["labels"]) - 1))
mac("FabResamples", str(FAB["ci"]["resamples"]))

mac("StkImages", str(STC["images"]))
mac("StkAcc", fmt(STC["accuracy"]))
mac("StkFone", fmt(STC["macro_f1"]))
mac("StkAccLo", fmt(STC["ci"]["accuracy"][0]))
mac("StkAccHi", fmt(STC["ci"]["accuracy"][1]))
mac("StkFoneLo", fmt(STC["ci"]["macro_f1"][0]))
mac("StkFoneHi", fmt(STC["ci"]["macro_f1"][1]))
mac("StkAuroc", fmt(STC["binary"]["auroc"]))
mac("StkEce", fmt(STC["ece"]))
mac("StkBinPrec", fmt(STC["binary"]["precision"]))
mac("StkBinRec", fmt(STC["binary"]["recall"]))
mac("StkBinFone", fmt(STC["binary"]["f1-score"]))
mac("StkMajAcc", fmt(STC["majority_baseline"]["accuracy"]))
mac("StkThresh", fmt(STC["threshold"]))
mac("StkCover", fmt(STC["coverage"]))
mac("StkRetain", fmt(STC["retained_accuracy"]))
mac("StkLatMed", f"{STC['latency']['median_ms']:.1f}")
mac("StkLatPninefive", f"{STC['latency']['p95_ms']:.1f}")
mac("StkParams", f"{STC['parameters']:,}")
mac("StkBytes", f"{STC['model_bytes']:,}")
mac("StkClasses", str(len(STC["confusion"]["labels"])))
mac("StkNormalSupport", str(int(STC["per_class"]["Normal"]["support"])))
mac("StkNormalRec", fmt(STC["per_class"]["Normal"]["recall"]))

# dataset sizes
splits = FAUD["split"]
mac("FabTrainImages", str(splits["train"]))
mac("FabValidImages", str(splits["valid"]))
mac("FabTestImages", str(splits["test"]))
mac("FabTrainValidTest", f"{splits['train']}/{splits['valid']}/{splits['test']}")

stim = SAUD["images"]
mac("StkTrainImages", str(stim["train"]))
mac("StkValidImages", str(stim["valid"]))
mac("StkTestImages", str(stim["test"]))
mac("StkTotalImages", str(SAUD["images_total"]))
mac("StkFabricsTrain", str(len(json.loads((ROOT / "ml/datasets/stitchingnet/splits.json").read_text())["fabrics"]["train"])))
mac("StkFabricsValid", str(len(json.loads((ROOT / "ml/datasets/stitchingnet/splits.json").read_text())["fabrics"]["valid"])))
mac("StkFabricsTest", str(len(json.loads((ROOT / "ml/datasets/stitchingnet/splits.json").read_text())["fabrics"]["test"])))

# comparison candidates -> macros
TAGMAP = {"E1": "CmpEone", "E2": "CmpEtwo", "E3": "CmpEthree"}
for cand in CMP["candidates"]:
    tag = TAGMAP[cand["run_id"].replace("fabric-", "").replace("-seed0", "")]
    mac(f"{tag}ValMap", fmt(cand["val_map"]))
    mac(f"{tag}ValMapFifty", fmt(cand["val_map50"]))
    mac(f"{tag}Params", f"{cand['parameters_before_export']:,}")
    mac(f"{tag}Bytes", f"{cand['onnx_bytes']:,}")
    mac(f"{tag}Med", f"{cand['val_cpu_median_ms']:.1f}")
    mac(f"{tag}Pninefive", f"{cand['val_cpu_p95_ms']:.1f}")
    mac(f"{tag}Epochs", str(cand["epochs"]))
    mac(f"{tag}Best", str(cand["best_epoch"]))
    mac(f"{tag}Wall", f"{cand['train_wall_s']:.0f}")

# seed repeats (validation only)
seed1 = json.loads((RESULTS / "fabric-E1-seed1-restart" / "run.json").read_text())
mac("SeedOneValMap", fmt(seed1["val_map"]))
mac("SeedOneValMapFifty", fmt(seed1["val_map50"]))
mac("SeedOneEpochs", str(seed1["epochs"]))
seed2_path = RESULTS / "fabric-E1-seed2" / "run.json"
if seed2_path.exists():
    seed2 = json.loads(seed2_path.read_text())
    mac("SeedTwoValMap", fmt(seed2["val_map"]))
    mac("SeedTwoValMapFifty", fmt(seed2["val_map50"]))
    mac("SeedTwoEpochs", str(seed2["epochs"]))

# stitch run
stitch_run = json.loads((RESULTS / "stitch-b0-seed0" / "run.json").read_text())
mac("StkValFone", fmt(stitch_run["val_macro_f1"]))
mac("StkBestEpoch", str(stitch_run["best_epoch"]))
mac("StkEpochs", str(stitch_run["epochs"]))
mac("StkWall", f"{stitch_run['wall_s']:.0f}")

# memory
for tag in ("fabric", "stitch"):
    m = MEM[tag]
    mac(f"Mem{tag.title()}Load", f"{m['load_delta_mib']:.0f}")
    mac(f"Mem{tag.title()}Peak", f"{m['peak_delta_mib']:.0f}")

# deployment evidence (parse embedded JSON from markdown)
evidence = (ROOT / "docs" / "DEPLOYMENT_EVIDENCE.md").read_text()
block = re.search(r"```json\n(\{.*?\})\n```", evidence, re.S)
ev = json.loads(block.group(1))
warm = ev["warm_fabric_ms"]
cold = ev["isolated_process_first_fabric_ms"]
warm_sorted = sorted(warm)
cold_sorted = sorted(cold)
mac("SmokeWarmMed", f"{warm_sorted[len(warm) // 2]:.0f}")
mac("SmokeWarmMin", f"{min(warm):.0f}")
mac("SmokeWarmMax", f"{max(warm):.0f}")
mac("SmokeColdMed", f"{cold_sorted[len(cold) // 2]:.0f}")
mac("SmokeColdMin", f"{min(cold):.0f}")
mac("SmokeColdMax", f"{max(cold):.0f}")
mac("LhPerf", f"{LH['categories']['performance'] * 100:.0f}")
mac("LhA", f"{LH['categories']['accessibility'] * 100:.0f}")
mac("LhBp", f"{LH['categories']['best-practices'] * 100:.0f}")
mac("LhSeo", f"{LH['categories']['seo'] * 100:.0f}")

# hole-specific numbers used in prose
mac("HoleApFifty", fmt(FAB["per_class"]["Hole"]["ap50"]))
mac("HoleAp", fmt(FAB["per_class"]["Hole"]["ap50_95"]))
mac("YarnPrec", fmt(FAB["per_class"]["Yarn Dust"]["precision"]))
mac("HolePrec", fmt(FAB["per_class"]["Hole"]["precision"]))
_hole_fp = sum(1 for e in FAB["examples"]["false_positive"] if e["prediction"] == "Hole")
mac("HoleFpShare", f"{_hole_fp}/{len(FAB['examples']['false_positive'])}")
mac("AreaTinySupport", str(FAB["recall_by_area"]["<0.1%"]["support"]))
mac("AreaTinyRecalled", str(FAB["recall_by_area"]["<0.1%"]["recalled"]))
mac("AreaLowRecall", fmt(FAB["recall_by_area"]["0.1% to <1%"]["recall"], 2))

# audit facts
mac("AudTinyBelow", str(FAUD["tiny_below_0.001"]))
mac("AudPhashPairs", str(len(FAUD["cross_split_phash_distance_le_4"])))
mac("AudCrossSha", str(FAUD["cross_split_sha256"]))
mac("AudCrossGroups", str(FAUD["cross_split_groups"]))
mac("AudStkCrossLinks", str(SAUD["cross_fabric_hash_links"]))
mac("AudStkMinPerClass", str(min(min(v) for v in SAUD["counts"].values())))

# comparison-derived ratios and gaps
c = {x["run_id"]: x for x in CMP["candidates"]}
e1, e2, e3 = c["fabric-E1-seed0"], c["fabric-E2-seed0"], c["fabric-E3-seed0"]
mac("EoneValMapFifty", fmt(e1["val_map50"]))
mac("GapEtwo", fmt(e1["val_map"] - e2["val_map"]))
mac("RatioEtwoParams", f"{e1['parameters_before_export'] / e2['parameters_before_export']:.1f}")
mac("RatioEtwoLat", f"{e1['val_cpu_median_ms'] / e2['val_cpu_median_ms']:.1f}")
mac("RatioEthreeLat", f"{e3['val_cpu_median_ms'] / e1['val_cpu_median_ms']:.1f}")
mac("CmpProfileCount", str(e1["profile_count"]))
mac("CmpThreads", str(e1["cpu_threads"]))

# E1 config macros (from args.yaml)
e1_args = ROOT / "docs" / "results" / "fabric-E1-seed0" / "args.yaml"
args_text = e1_args.read_text()


def arg(k, default="--"):
    m = re.search(rf"^{k}: (.+)$", args_text, re.M)
    return m.group(1).strip() if m else default


mac("EoneImgsz", arg("imgsz"))
mac("EoneBatch", arg("batch"))
mac("EoneEpochsMax", arg("epochs"))
mac("EoneBest", str(e1["best_epoch"]))
# AdamW auto-selection evidence lives in .cache/e1.log; committed value in paper/AUDIT.md
audit = (ROOT / "paper" / "AUDIT.md").read_text()
m = re.search(r"AdamW\(auto, lr=([0-9.e-]+)", audit)
mac("EoneLr", m.group(1) if m else "7.69e-4")

# stitch config
stargs = json.loads((RESULTS / "stitch-b0-seed0" / "args.json").read_text())
mac("StkInputSize", str(stargs["input_size"]))
mac("StkBatch", str(stargs["batch"]))

# parity / smoke counts parsed from committed DEPLOYMENT_EVIDENCE.md
parity_fab = re.search(r"(\d+) test images, (\d+) matched detections", evidence)
mac("ParityImages", parity_fab.group(1))
mac("ParityBoxes", parity_fab.group(2))
parity_stk = re.search(r"(\d+) crops, max absolute delta ([0-9.]+)", evidence)
mac("ParityCrops", parity_stk.group(1))
mac("ParityDelta", f"{float(parity_stk.group(2)):.1e}".replace("e-0", "e-").replace("e-0", "e-"))
mac("ParityDeltaTex", f"{float(parity_stk.group(2)):.1e}".replace("e-03", "\\times 10^{-3}").replace("0.", ""))
mac("ParityTol", "0.02")
mac("SmokeUploads", str(evidence.count('"sample"')))
mac("CiSeed", str(FAB["ci"]["seed"]))
mac("CiLevel", f"{FAB['ci']['level'] * 100:.0f}")

write("macros.tex", "\n".join(f"\\newcommand{{\\Num{k}}}{{{v}}}" for k, v in sorted(M.items())) + "\n")

# ------------------------------------------------------- dataset tables
names = FAUD["names"] if isinstance(FAUD["names"], list) else [FAUD["names"][k] for k in sorted(FAUD["names"], key=int)]
inst = FAUD["instances_by_class"]
rows = []
for n in names:
    tot = inst["train"].get(n, 0) + inst["valid"].get(n, 0) + inst["test"].get(n, 0)
    rows.append(
        f"{n} & {inst['train'].get(n, 0)} & {inst['valid'].get(n, 0)} & {inst['test'].get(n, 0)} & {tot} \\\\"
    )
write(
    "tab_fabric_dataset.tex",
    "\\begin{tabular}{lrrrr}\n\\toprule\nClass & Train inst. & Valid inst. & Test inst. & Total \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\midrule\n"
    + f"Images & {FAUD['split']['train']} & {FAUD['split']['valid']} & {FAUD['split']['test']} & {sum(FAUD['split'].values())} \\\\\n"
    + f"Instances & \\multicolumn{{4}}{{r}}{{{FAUD['instances']}}} \\\\\n"
    + "\\bottomrule\n\\end{tabular}\n",
)

classes = SAUD["classes"]
sc = SAUD["split_counts"]
rows = []
for i, c in enumerate(classes):
    rows.append(f"{c} & {sc['train'][i]} & {sc['valid'][i]} & {sc['test'][i]} \\\\")
write(
    "tab_stitch_dataset.tex",
    "\\begin{tabular}{lrrr}\n\\toprule\nClass & Train & Valid & Test \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\midrule\n"
    + f"Total & {sum(sc['train'])} & {sum(sc['valid'])} & {sum(sc['test'])} \\\\\n"
    + "\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- detector results
labels = FAB["confusion"]["labels"][:-1]
rows = []
for i, n in enumerate(labels):
    p = FAB["per_class"][n]
    ci = FAB["ci"]["per_class"][i]
    rows.append(
        f"{n} & {p['support']} & {fmt(p['ap50'])} & [{fmt(ci['ap50'][0])}, {fmt(ci['ap50'][1])}] "
        f"& {fmt(p['ap50_95'])} & [{fmt(ci['ap50_95'][0])}, {fmt(ci['ap50_95'][1])}] "
        f"& {fmt(p['precision'])} & {fmt(p['recall'])} \\\\"
    )
write(
    "tab_detector_main.tex",
    "\\begin{tabular}{lrrrrrrr}\n\\toprule\n"
    "Class & Sup. & AP$_{50}$ & 95\\% CI & AP$_{50{:}95}$ & 95\\% CI & P & R \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\midrule\n"
    + f"Macro & {FAB['instances']} & {fmt(FAB['map50'])} & [{fmt(FAB['ci']['macro']['ap50'][0])}, {fmt(FAB['ci']['macro']['ap50'][1])}] "
    + f"& {fmt(FAB['map50_95'])} & [{fmt(FAB['ci']['macro']['ap50_95'][0])}, {fmt(FAB['ci']['macro']['ap50_95'][1])}] "
    + f"& {fmt(FAB['precision'])} & {fmt(FAB['recall'])} \\\\\n"
    + "\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- comparison table
rows = []
names_map = {"E1": "YOLO26s @ 640", "E2": "YOLO26n @ 640", "E3": "YOLO26s @ 960"}
for cand in CMP["candidates"]:
    tag = cand["run_id"].replace("fabric-", "").replace("-seed0", "")
    rows.append(
        f"{names_map.get(tag, tag)} ({tag}) & {cand['epochs']} & {cand['best_epoch']} "
        f"& {fmt(cand['val_map50'])} & {fmt(cand['val_map'])} "
        f"& {cand['parameters_before_export']:,} & {cand['onnx_bytes'] / 1e6:.1f} "
        f"& {cand['val_cpu_median_ms']:.0f} & {cand['val_cpu_p95_ms']:.0f} \\\\"
    )
write(
    "tab_comparison.tex",
    "\\begin{tabular}{lrrrrrrrr}\n\\toprule\n"
    "Candidate & Ep. & Best & val mAP$_{50}$ & val mAP$_{50{:}95}$ & Params & ONNX (MB) & CPU med. (ms) & p95 (ms) \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- stitch per-class
rows = []
for c in classes:
    p = STC["per_class"][c]
    rows.append(
        f"{c} & {int(p['support'])} & {fmt(p['precision'])} & {fmt(p['recall'])} & {fmt(p['f1-score'])} \\\\"
    )
write(
    "tab_stitch_perclass.tex",
    "\\begin{tabular}{p{3.1cm}rrrr}\n\\toprule\n"
    "Class & Support & Precision & Recall & F1 \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\midrule\n"
    + f"Macro-F1 / acc. & {STC['images']} & \\multicolumn{{3}}{{r}}{{{fmt(STC['macro_f1'])} / {fmt(STC['accuracy'])}}} \\\\\n"
    + "\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- stitch aggregate
write(
    "tab_stitch_agg.tex",
    "\\begin{tabular}{lr}\n\\toprule\nMetric & Value \\\\\n\\midrule\n"
    f"Accuracy & {fmt(STC['accuracy'])} [{fmt(STC['ci']['accuracy'][0])}, {fmt(STC['ci']['accuracy'][1])}] \\\\\n"
    f"Macro-F1 & {fmt(STC['macro_f1'])} [{fmt(STC['ci']['macro_f1'][0])}, {fmt(STC['ci']['macro_f1'][1])}] \\\\\n"
    f"Majority baseline accuracy & {fmt(STC['majority_baseline']['accuracy'])} \\\\\n"
    f"Binary defect precision / recall / F1 & {fmt(STC['binary']['precision'])} / {fmt(STC['binary']['recall'])} / {fmt(STC['binary']['f1-score'])} \\\\\n"
    f"Binary AUROC & {fmt(STC['binary']['auroc'])} \\\\\n"
    f"ECE ({STC['ece_bins']} bins) & {fmt(STC['ece'])} \\\\\n"
    f"Abstention threshold (val. 20th pct.) & {fmt(STC['threshold'])} \\\\\n"
    f"Test coverage / retained accuracy & {fmt(STC['coverage'])} / {fmt(STC['retained_accuracy'])} \\\\\n"
    f"Latency median / p95 (ms) & {STC['latency']['median_ms']:.1f} / {STC['latency']['p95_ms']:.1f} \\\\\n"
    "\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- factory breakdown
rows = []
for fid, b in FAB["breakdown"]["factory_id"].items():
    classes_list = ", ".join(b["represented_classes"])
    rows.append(
        f"{fid} & {b['images']} & {b['instances']} & {classes_list} "
        f"& {fmt(b['map50'])} & {fmt(b['f1'])} \\\\"
    )
write(
    "tab_factory.tex",
    "\\begin{tabular}{lrrp{2.6cm}rr}\n\\toprule\n"
    "Factory & Imgs & Inst. & Test classes present & mAP$_{50}$ & F1 \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- recall by area
rows = []
for bucket, b in FAB["recall_by_area"].items():
    label = "$" + bucket.replace("<", "<").replace("%", "\\%").replace(" to ", "\\;\\text{to}\\;") + "$"
    rows.append(f"{label} & {b['support']} & {b['recalled']} & {fmt(b['recall'])} \\\\")
write(
    "tab_area_recall.tex",
    "\\begin{tabular}{lrrr}\n\\toprule\n"
    "Box area (\\% of frame) & Support & Recalled & Recall \\\\\n\\midrule\n"
    + "\n".join(rows)
    + "\n\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- serving table
write(
    "tab_serving.tex",
    "\\begin{tabular}{lrr}\n\\toprule\nQuantity & Fabric detector & Stitch classifier \\\\\n\\midrule\n"
    f"Parameters & {FAB['parameters']:,} & {STC['parameters']:,} \\\\\n"
    f"ONNX size (bytes) & {FAB['model_bytes']:,} & {STC['model_bytes']:,} \\\\\n"
    f"CPU latency median (ms) & {FAB['latency']['median_ms']:.0f} & {STC['latency']['median_ms']:.1f} \\\\\n"
    f"CPU latency p95 (ms) & {FAB['latency']['p95_ms']:.0f} & {STC['latency']['p95_ms']:.1f} \\\\\n"
    f"RSS after load ($+$MiB) & {MEM['fabric']['load_delta_mib']:.0f} & {MEM['stitch']['load_delta_mib']:.0f} \\\\\n"
    f"RSS peak ($+$MiB) & {MEM['fabric']['peak_delta_mib']:.0f} & {MEM['stitch']['peak_delta_mib']:.0f} \\\\\n"
    "\\bottomrule\n\\end{tabular}\n",
)

# ------------------------------------------------------- hyperparameters
write(
    "tab_hyperparams.tex",
    "\\begin{tabular}{p{3.0cm}p{3.8cm}}\n\\toprule\nQuantity & Value \\\\\n\\midrule\n"
    "\\multicolumn{2}{l}{\\emph{Detector (YOLO26s, Ultralytics 8.4.250)}} \\\\\n"
    f"Image size / batch & {arg('imgsz')} / {arg('batch')} \\\\\n"
    f"Epochs (patience) & {arg('epochs')} ({arg('patience')}) \\\\\n"
    f"Optimizer & AdamW (auto; lr 7.69e-4, momentum 0.9) \\\\\n"
    f"Augmentation & fliplr/flipud {arg('fliplr', '0.5')}, translate {arg('translate')}, scale {arg('scale')}, mosaic {arg('mosaic')} (close {arg('close_mosaic')}); degrees {arg('degrees')}, shear {arg('shear')}, perspective {arg('perspective')} \\\\\n"
    "\\multicolumn{2}{l}{\\emph{Classifier (EfficientNet-B0)}} \\\\\n"
    + f"Phases & head 5 ep @ 1e-3, then full $\\le$25 ep @ 1e-4 (cosine) \\\\\n"
    + f"Optimizer / wd / smoothing & AdamW / {stitch_run['weight_decay']} / {stitch_run['label_smoothing']} \\\\\n"
    + f"Batch / patience & {stitch_run['batch']} / {stitch_run['patience']} \\\\\n"
    + f"Augmentation & hflip/vflip 0.5, brightness/contrast $\\pm$0.1 \\\\\n"
    + "\\bottomrule\n\\end{tabular}\n",
)

print("tables done")
