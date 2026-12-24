"""Fail on drift between the release, independent audit, publications and UI.

The source-checkout path needs only Python and full Git history. The paper
gate additionally uses the installed paper dependencies. Nothing is rewritten.
"""

import argparse
import ast
import csv
import math
import re
import statistics
import subprocess
import sys

from ml.common import DOCS, MODELS, RESULTS, ROOT, read, sha
from scripts.render_results import END, START, blocks, rendered
from scripts.verify_results import verify

# A new study must explicitly review the binding as well as create its own tag.
FREEZE = "a99d66fdccbce965692ff75d635c99a1b8a7442f"
FROZEN_INPUTS = (
    "docs/results",
    "docs/hardware.json",
    "docs/screenshots",
    "docs/EXPERIMENT_LOG.md",
    "ml/datasets/stitchingnet/splits.json",
    "ml/evaluation/detection.py",
    "ml/evaluation/evaluate_stitch.py",
    "backend/app/main.py",
    "backend/tests/test_fabric_parity.py",
    "requirements-ml.txt",
    "deploy/models",
    "frontend/public/samples",
    "frontend/src/samples.json",
    "frontend/src/headlines.json",
)


def require(test, message):
    if not test:
        raise ValueError(message)


def check_freeze():
    tag = subprocess.run(
        [
            "git",
            "rev-parse",
            "--verify",
            "--quiet",
            "refs/tags/results-freeze^{commit}",
        ],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )
    require(
        tag.returncode == 0 and tag.stdout.strip() == FREEZE,
        "Missing or moved results-freeze; use a full clone with the reviewed tag",
    )
    diff = subprocess.run(
        ["git", "diff", "--quiet", FREEZE, "--", *FROZEN_INPUTS],
        cwd=ROOT,
        check=False,
    )
    require(diff.returncode == 0, "Evidence or manifest changed after results-freeze")


def same(actual, expected, field):
    if not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12):
        raise ValueError(f"{field}: {actual} != {expected}")


def check_matrix(report, fabric):
    rows = report["per_class"]
    labels = [*rows, "Background"] if fabric else list(rows)
    cm = report["confusion"]["counts"]
    require(labels == report["confusion"]["labels"], "matrix labels")
    require(
        len(cm) == len(labels) and all(len(row) == len(labels) for row in cm),
        "matrix shape",
    )
    totals = list(map(sum, cm))
    columns = list(map(sum, zip(*cm, strict=True)))
    for i, row in enumerate(cm):
        for j, count in enumerate(row):
            require(isinstance(count, int) and count >= 0, "matrix count")
            same(
                report["confusion"]["normalized"][i][j],
                count / max(1, totals[i]),
                "normalized confusion",
            )
    f1 = []
    for i, (key, row) in enumerate(rows.items()):
        hits = cm[i][i]
        same(row["support"], totals[i], key + " support")
        same(row["precision"], hits / max(1, columns[i]), key + " precision")
        same(row["recall"], hits / max(1, totals[i]), key + " recall")
        f1.append(2 * hits / max(1, totals[i] + columns[i]))
        same(row["f1" if fabric else "f1-score"], f1[-1], key + " f1")
        if fabric:
            require(
                [row[k] for k in ("tp", "fp", "fn")]
                == [hits, columns[i] - hits, totals[i] - hits],
                key + " counts",
            )
            same(statistics.mean(row["pr50"]), row["ap50"], key + " PR integral")
    actual = sum(totals[: len(rows)])
    predicted = sum(columns[: len(rows)])
    hits = sum(cm[i][i] for i in range(len(rows)))
    if fabric:
        require(
            (hits, predicted - hits, actual - hits, actual)
            == tuple(report[k] for k in ("tp", "fp", "fn", "instances")),
            "detection counts",
        )
        same(report["precision"], hits / predicted, "pooled precision")
        same(report["recall"], hits / actual, "pooled recall")
        same(report["f1"], 2 * hits / (predicted + actual), "pooled F1")
        for metric in ("ap50", "ap50_95"):
            same(
                report["m" + metric],
                statistics.mean(v[metric] for v in rows.values()),
                metric,
            )
    else:
        same(report["images"], actual, "stitch count")
        same(report["accuracy"], hits / actual, "stitch accuracy")
        same(report["macro_f1"], statistics.mean(f1), "stitch macro F1")
    return [
        statistics.mean(v[k] for v in rows.values()) for k in ("precision", "recall")
    ] + [statistics.mean(f1)]


def csv_rows(path):
    with path.open(newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, skipinitialspace=True))


def check_sources():
    selection = read(RESULTS / "fabric_selection.json")
    chosen = max(selection["candidates"], key=lambda x: (x["val_map"], x["val_map50"]))
    require(chosen == selection["selected"], "detector validation choice")
    profiles = read(RESULTS / "fabric_comparison.json")["candidates"]
    for entry, row in zip(
        profiles, csv_rows(RESULTS / "fabric_comparison.csv"), strict=True
    ):
        for key, value in entry.items():
            if isinstance(value, str):
                require(row[key] == value, key)
            else:
                require(ast.literal_eval(row[key]) == value, key)
        run = read(RESULTS / entry["run_id"] / "run.json")
        require(run in selection["candidates"], "profile not a candidate")
        for key in ("epochs", "seed", "val_map", "val_map50", "best_epoch"):
            require(run[key] == entry[key], key)
        same(run["wall_s"], entry["train_wall_s"], "training wall time")
    for path in RESULTS.glob("*/run.json"):
        run = read(path)
        rows = csv_rows(path.with_name("results.csv"))
        require(len(rows) == run["epochs"], "epoch count")
        if "experiment" in run:
            best = max(
                rows,
                key=lambda r: (
                    float(r["metrics/mAP50-95(B)"]),
                    float(r["metrics/mAP50(B)"]),
                ),
            )
            same(float(best["metrics/mAP50-95(B)"]), run["val_map"], "validation mAP")
            same(float(best["metrics/mAP50(B)"]), run["val_map50"], "validation mAP50")
        else:
            best = max(rows, key=lambda r: float(r["valid_macro_f1"]))
            same(
                float(best["valid_macro_f1"]),
                run["val_macro_f1"],
                "validation macro F1",
            )
        require(int(best["epoch"]) == run["best_epoch"], "best epoch")
    gallery = read(RESULTS / "qualitative_predictions.json")
    ui = read(ROOT / "frontend/src/samples.json")
    proof = read(RESULTS / "independent_replay.json")
    parity = read(RESULTS / "parity.json")
    memory = read(RESULTS / "runtime_memory.json")
    http = read(RESULTS / "local_http.json")
    samples = {}
    for name in ("fabric", "stitch"):
        fabric = name == "fabric"
        report = read(RESULTS / f"{name}_test_report.json")
        audit = read(RESULTS / f"{name}_audit.json")
        point = read(RESULTS / f"{name}_operating_point.json")
        config = read(MODELS / f"{name}_inference_config.json")
        require(
            read(MODELS / f"{name}_test_report.json") == report, name + " API report"
        )
        require(
            config["version"] == report["run_id"] == config["training"]["run_id"],
            "release ID",
        )
        require(
            config["training"] == read(RESULTS / report["run_id"] / "run.json"),
            "training config",
        )
        for row, archived in zip(
            config["history"],
            csv_rows(RESULTS / report["run_id"] / "results.csv"),
            strict=True,
        ):
            require(
                row
                == {k: v if k == "phase" else float(v) for k, v in archived.items()},
                "API epoch history",
            )
        require(
            report["onnx_sha256"]
            == point["onnx_sha256"]
            == config["sha256"]
            == gallery[name + "_sha256"]
            == http["graphs"][name]
            == proof[name]["onnx_sha256"]
            == parity[name]["onnx_sha256"]
            == memory[name]["graph_sha256"],
            "graph lineage",
        )
        require(report["model_bytes"] == memory[name]["graph_bytes"], "model bytes")
        require(
            report["threshold"] == point["threshold"] == config["threshold"],
            "locked cutoff",
        )
        require(
            config["dataset"]["split"] == audit["split" if fabric else "images"],
            "dataset split",
        )
        require(
            report["images"]
            == proof[name]["images"]
            == config["dataset"]["split"]["test"]
            == report["latency"]["count"],
            "test count",
        )
        require(
            config["classes"]
            == list(report["per_class"])
            == audit["names" if fabric else "classes"],
            "class order",
        )
        require(
            report["ci"]["seed"] == proof["seed"] == 0
            and report["ci"]["resamples"] == proof["resamples"] >= 1000,
            "bootstrap protocol",
        )
        for observed, verified in zip(
            check_matrix(report, fabric),
            proof[name]["macro_precision_recall_f1"],
            strict=True,
        ):
            same(observed, verified, name + " independent macro score")
        if fabric:
            require(chosen == config["training"], "detector identity")
            require(config["colors"] == ui["colors"], "class colors")
            winner = max(point["sweep"], key=lambda r: (r["f1"], r["threshold"]))
            require(
                all(point[k] == v for k, v in winner.items()), "validation sweep winner"
            )
            require(
                report["conf_floor"] == point["conf_floor"] == config["conf_floor"],
                "display floor",
            )
            for i, (label, row) in enumerate(report["per_class"].items()):
                require(
                    row["support"] == audit["instances_by_class"]["test"][label],
                    "class support",
                )
                for metric in ("ap50", "ap50_95"):
                    same(row[metric], proof[name]["coco_" + metric][i], "COCO " + label)
            for key in ("images", "instances", "tp", "fp", "fn"):
                same(
                    sum(v[key] for v in report["breakdown"]["factory_id"].values()),
                    report[key],
                    "factory " + key,
                )
        else:
            require(
                [r["support"] for r in report["per_class"].values()]
                == audit["split_counts"]["test"],
                "crop support",
            )
            same(
                report["coverage"],
                proof[name]["retained"] / report["images"],
                "retained crop fraction",
            )
            require(
                list(proof[name]["per_class_f1_ci"]) == config["classes"], "class CIs"
            )
        times = memory[name]["forward_ms"]
        same(statistics.median(times), memory[name]["median_ms"], "profile median")
        same(
            statistics.quantiles(times, n=100, method="inclusive")[94],
            memory[name]["p95_ms"],
            "profile p95",
        )
        require(
            len(times) == memory[name]["calls"] and memory[name]["threads"] == 1,
            "profile count",
        )
        for sample, item in zip(gallery[name], ui[name], strict=True):
            labels = (
                list(dict.fromkeys(box["class"] for box in sample["ground_truth"]))
                if fabric
                else [sample["class"]]
            )
            require(
                item == {"file": sample["file"], "label": ", ".join(labels)},
                "UI reference labels",
            )
            digest = sha(ROOT / "frontend/public/samples" / item["file"])
            require(digest == sample["sha256"], "sample bytes")
            samples[item["file"]] = digest
        require(
            {v for entry in ui[name] for v in entry["label"].split(", ")}
            == set(config["classes"]),
            "missing sample class",
        )
    require(
        {r["sample"]: r["sha256"] for r in http["comparisons"]} == samples,
        "HTTP sample identity",
    )
    require(
        http["environment"] == "local" and http["health"]["status"] == "ok",
        "HTTP scope",
    )
    headlines = read(ROOT / "frontend/src/headlines.json")
    fabric = read(RESULTS / "fabric_test_report.json")
    stitch = read(RESULTS / "stitch_test_report.json")
    require(
        (
            headlines["map50"],
            headlines["map"],
            headlines["accuracy"],
            headlines["graph"],
        )
        == (
            fabric["map50"],
            fabric["map50_95"],
            stitch["accuracy"],
            fabric["onnx_sha256"][:12],
        ),
        "landing page metrics",
    )


def numeric_lines(source):
    """Non-generated numbers (versions, protocols, command output, etc.).

    Freeze the whole context, not just a set of acceptable numeric values:
    swapping two correct numbers between different claims must fail too.
    """
    return [line.strip() for line in source.splitlines() if re.search(r"\d", line)]


def check_text(name, source, generated, baseline):
    if generated is not None:
        require(
            source == rendered(source, generated),
            f"{name}: run python -m scripts.render_results",
        )
        for marker in (START, END):
            require(baseline.count(marker) == 1, name + ": incomplete reference")
        source = rendered(source, "")
        baseline = rendered(baseline, "")
    require(
        numeric_lines(source) == numeric_lines(baseline),
        name + ": numeric prose changed outside its reviewed source block",
    )


def published():
    # This is the revision of the separately reviewed protocol, logs and UI
    # literals. It is NOT the source for any generated estimate. Those are
    # regenerated above. Later edits to non-generated numbers need review.
    revision = "a57c2a9"
    expected = blocks()
    paths = [
        ROOT / "README.md",
        *DOCS.glob("*.md"),
        *(ROOT / "frontend/src").glob("*.ts*"),
    ]
    for path in paths:
        name = path.relative_to(ROOT).as_posix()
        if name in {"docs/FLAW_LOG.md", "docs/DEMO_RUNBOOK.md"}:
            # Register and presentation times are not measures. Do not let
            # these pages become an alternate hard-coded scoreboard.
            require(
                not re.search(
                    r"\d+(?:\.\d+)?\s*%|\b\d+\.\d+\s*(?:ms|MiB|seconds)\b",
                    path.read_text(encoding="utf8"),
                ),
                name + ": link to a generated result instead",
            )
            continue
        archived = subprocess.check_output(
            ["git", "show", f"{revision}:{name}"], cwd=ROOT
        ).decode("utf8")
        source = path.read_text(encoding="utf8")
        check_text(name, source, expected.get(name), archived)
    require(all((ROOT / name).exists() for name in expected), "missing publication")
    # Bind the audit transcript to the actual reports, not just a text snapshot.
    evidence = (DOCS / "EVALUATION_REPORT.md").read_text(encoding="utf8")
    for path in RESULTS.glob("*/run.json"):
        run = read(path)
        row = re.search(
            r"^" + re.escape(run["run_id"]) + r"\s+(\d+)/(\d+)\s+([\d.]+)\s+([\d.]+)$",
            evidence,
            re.MULTILINE,
        )
        require(row is not None, "missing run in audit")
        same(int(row[1]), run["epochs"], "audit epochs")
        same(int(row[2]), run["best_epoch"], "audit optimum")
        same(float(row[3]), run.get("val_map", run.get("val_macro_f1")), "audit score")
        same(float(row[4]), round(run["wall_s"], 3), "audit duration")
    f = read(RESULTS / "fabric_test_report.json")
    s = read(RESULTS / "stitch_test_report.json")
    points = re.search(
        r"AP50, AP50:95 (\S+) (\S+) TP FP FN (\d+) (\d+) (\d+)", evidence
    )
    for value, key in zip(
        points.groups(), ("map50", "map50_95", "tp", "fp", "fn"), strict=True
    ):
        same(float(value), f[key], "audit " + key)
    replay = re.search(
        r"match: accuracy (\S+) .* binary AUROC (\S+) retained (\d+) normal correct (\d+)",
        evidence,
    )
    require(replay is not None, "audit classifier transcript")
    same(float(replay[1]), s["accuracy"], "audit classifier accuracy")
    same(float(replay[2]), s["binary"]["auroc"], "audit rank AUROC")
    same(int(replay[3]) / s["images"], s["coverage"], "audit coverage")
    same(int(replay[4]), s["confusion"]["counts"][0][0], "audit Normal")
    exp = (DOCS / "EXPERIMENT_LOG.md").read_text(encoding="utf8")
    for key in ("map50", "map50_95", "f1"):
        require(f"{f[key]:.5f}" in exp, "experiment log " + key)
    for key in ("accuracy", "macro_f1", "ece"):
        require(f"{s[key]:.5f}" in exp, "experiment log " + key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--pre-freeze",
        action="store_true",
        help="Check the frozen inputs before regenerating the paper (skip TeX audit)",
    )
    args = parser.parse_args()
    check_freeze()
    verify(False)
    check_sources()
    published()
    print(
        "Reports, raw counts, independent scores, validation history, timings, samples, UI and publication blocks agree."
    )
    if not args.pre_freeze:
        subprocess.run(
            [sys.executable, "-B", "paper/tools/audit_claims.py", "--check"],
            cwd=ROOT,
            check=True,
        )


if __name__ == "__main__":
    main()
