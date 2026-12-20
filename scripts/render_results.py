"""Update only delimited report sections from immutable evaluation artifacts."""

from ml.common import RESULTS, ROOT, read


def render():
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
        f"ONNX Runtime CPU ({latency['threads']} thread, forward only): "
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
    path = ROOT / "README.md"
    before, rest = path.read_text(encoding="utf-8").split("<!-- generated:start -->")
    _, after = rest.split("<!-- generated:end -->")
    path.write_text(
        before
        + "<!-- generated:start -->\n"
        + "\n".join(lines)
        + "\n<!-- generated:end -->"
        + after,
        encoding="utf-8",
    )
    report_path = ROOT / "docs/REPORT.md"
    prefix, remaining = report_path.read_text(encoding="utf-8").split(
        "<!-- generated:start -->"
    )
    _, suffix = remaining.split("<!-- generated:end -->")
    block = "\n".join(lines).replace("(docs/results/", "(results/")
    report_path.write_text(
        prefix
        + "<!-- generated:start -->\n"
        + block
        + "\n<!-- generated:end -->"
        + suffix,
        encoding="utf-8",
    )


if __name__ == "__main__":
    render()
