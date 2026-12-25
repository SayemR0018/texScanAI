"""Update only delimited report sections from immutable evaluation artifacts."""

from statistics import median, quantiles

from ml.common import RESULTS, ROOT, read

START = "<!-- generated:start -->"
END = "<!-- generated:end -->"


def blocks():
    report = read(RESULTS / "fabric_test_report.json")
    selected = read(RESULTS / "fabric_selection.json")["selected"]
    candidates = read(RESULTS / "fabric_comparison.json")["candidates"]
    ci = report["ci"]["macro"]
    latency = report["latency"]
    lines = [
        f"Fabric test: `{selected['run_id']}`, scored by `{report['command']}` at `{report['commit']}`.",
        "",
        "| Experiment | Input | Epochs | Val mAP50 | Val mAP50-95 | Training (min) | CPU median (ms, validation) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in candidates:
        lines.append(
            f"| {row['run_id']} | {row['side']} | {row['epochs']} | {row['val_map50']:.2%} | "
            f"{row['val_map']:.2%} | {row['train_wall_s'] / 60:.1f} | {row['val_cpu_median_ms']:.1f} |"
        )
    lines.extend(
        [
            "",
            (
                f"**{report['images']} test images, {report['instances']} targets**. "
                f"{report['ci']['resamples']:,} image resamples for {report['ci']['level']:.0%} percentile intervals."
            ),
            "",
            "| Test metric | Estimate | Interval |",
            "|---|---:|---:|",
        ]
    )
    for key, display in [("ap50", "mAP50"), ("ap50_95", "mAP50-95")]:
        low, high = ci[key]
        lines.append(
            f"| {display} | {report['m' + key]:.2%} | {low:.2%} to {high:.2%} |"
        )
    lines.append(
        f"\nAt the validation-selected confidence of {report['threshold']:.0%}: "
        f"precision {report['precision']:.2%}, recall {report['recall']:.2%}, F1 {report['f1']:.2%}. "
        f"{report['tp']} matches, {report['fp']} false positives and {report['fn']} misses. "
        f"Original test ONNX Runtime CPU ({latency['threads']} thread, forward only, first call included): "
        f"median {latency['median_ms']:.1f} ms, p95 {latency['p95_ms']:.1f} ms."
    )
    stitch = read(RESULTS / "stitch_test_report.json")
    training = read(RESULTS / stitch["run_id"] / "run.json")
    lines.append(
        f"\nStitchingNet: `{stitch['run_id']}` scored by `{stitch['command']}` at `{stitch['commit']}`. "
        f"Training took {training['wall_s'] / 60:.1f} min. Best validation macro-F1 "
        f"{training['val_macro_f1']:.2%} at epoch {training['best_epoch']}."
    )
    lines.append(
        f"\n| Held-out fabrics ({stitch['images']:,} crops) | Estimate | Image bootstrap interval |\n|---|---:|---:|"
    )
    for key, display in [("accuracy", "Accuracy"), ("macro_f1", "Macro-F1")]:
        low, high = stitch["ci"][key]
        lines.append(f"| {display} | {stitch[key]:.2%} | {low:.2%} to {high:.2%} |")
    lines.append(
        f"\nMajority baseline accuracy: {stitch['majority_baseline']['accuracy']:.2%}. "
        f"Defect-vs-normal AUROC: {stitch['binary']['auroc']:.4f}; multiclass ECE: {stitch['ece']:.4f}. "
        f"**Normal recall was {stitch['per_class']['Normal']['recall']:.2%}. Do not use this classifier for pass/fail decisions.** "
        "[Full classifier report](docs/results/stitch_test_report.json)."
    )
    text = "\n".join(lines)
    audit = read(RESULTS / "independent_replay.json")
    parity = read(RESULTS / "parity.json")
    small = report["recall_by_area"]["<0.1%"]
    fabric_card = (
        f"On {report['images']} test frames ({report['instances']} targets), "
        f"mAP50 was {report['map50']:.2%} and mAP50–95 was {report['map50_95']:.2%}. "
        f"At {report['threshold']:.0%} confidence: pooled F1 {report['f1']:.2%}, "
        f"macro-F1 {audit['fabric']['macro_precision_recall_f1'][2]:.2%}. "
        f"Hole accounted for {report['per_class']['Hole']['fp']} of {report['fp']} extra detections. "
        f"Below 0.1% frame area, {small['recalled']}/{small['support']} targets were recalled. "
        f"The AP scoring floor was {report['ap_floor']:.3f}; the transport floor is {report['conf_floor']:.2f}."
    )
    stitch_card = (
        f"All {stitch['images']:,} test crops: accuracy {stitch['accuracy']:.2%}, "
        f"macro-F1 {stitch['macro_f1']:.2%}, Normal correct "
        f"{stitch['confusion']['counts'][0][0]}/{int(stitch['per_class']['Normal']['support'])}. "
        f"The validation cutoff {stitch['threshold']:.6f} retained {audit['stitch']['retained']:,} crops "
        f"({stitch['coverage']:.2%}); accuracy there was {stitch['retained_accuracy']:.2%}. "
        f"The initial numerical parity criterion failed on {len(parity['stitch']['strict_failures'])} "
        f"of {parity['stitch']['samples']} crops, with {parity['stitch']['decision_disagreements']} decision changes."
    )
    http = read(RESULTS / "local_http.json")
    memory = read(RESULTS / "runtime_memory.json")
    profiling = [
        "| Loopback observation | Calls | Median (ms) | p95 (ms) |",
        "|---|---:|---:|---:|",
    ]
    for title, values in [
        (
            "Surface gallery",
            [r["ms"] for r in http["comparisons"] if r["sample"].startswith("BDFD9_")],
        ),
        (
            "Stitch gallery",
            [
                r["ms"]
                for r in http["comparisons"]
                if not r["sample"].startswith("BDFD9_")
            ],
        ),
        ("Repeated warm surface request", http["warm_fabric_ms"]),
        (
            "Fresh local process through first surface response",
            http["isolated_process_first_fabric_ms"],
        ),
    ]:
        profiling.append(
            f"| {title} | {len(values)} | {median(values):.1f} | {quantiles(values, n=100, method='inclusive')[94]:.1f} |"
        )
    profiling += [
        "",
        (
            "The repeated requests use `BDFD9_0339.webp`. Median averages the two middle values for even counts. "
            "The p95 uses linear interpolation. Cold includes process creation, imports, startup, both graph loads "
            "and the first HTTP response, not cloud provisioning. Gallery timings include client file reads."
        ),
        "",
        "| Isolated validation process | Warmups | Timed forwards | Median (ms) | p95 (ms) | Peak working set (MiB) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for name in ("fabric", "stitch"):
        p = memory[name]
        profiling.append(
            f"| {name} | {p['warmup']} | {p['calls']} | {p['median_ms']:.1f} | {p['p95_ms']:.1f} | {p['rss_peak_mib']:.1f} |"
        )
    return {
        "README.md": text,
        "docs/REPORT.md": text.replace("(docs/results/", "(results/"),
        "docs/MODEL_CARD_fabric.md": fabric_card,
        "docs/MODEL_CARD_stitch.md": stitch_card,
        "docs/DEPLOYMENT_EVIDENCE.md": "\n".join(profiling),
        "docs/VIVA_QA.md": fabric_card + "\n\n" + stitch_card,
    }


def rendered(source, block):
    before, rest = source.split(START)
    _, after = rest.split(END)
    return f"{before}{START}\n{block}\n{END}{after}"


def render():
    for name, block in blocks().items():
        path = ROOT / name
        source = path.read_text(encoding="utf-8")
        output = rendered(source, block)
        if source != output:
            path.write_text(output, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    render()
