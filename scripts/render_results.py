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


if __name__ == "__main__":
    render()
