"""Validation-only robustness check: the original seed-zero choice stays locked."""

import statistics
import subprocess
import sys

import yaml

from ml.common import RESULTS, RUNS, log, provenance, read, register, save


def repeat():
    original = read(RESULTS / "fabric_selection.json")["selected"]
    config = yaml.safe_load((RESULTS / original["run_id"] / "args.yaml").read_text())
    exp = original["experiment"]
    runs = [original]
    for seed in (1, 2):
        name = f"fabric-{exp}-seed{seed}"
        # Preserve an interrupted run. A fresh seeded replay avoids relying
        # on restoration of augmentation RNGs and dataloader worker state.
        suffix = ""
        if (RUNS / name).exists() and not (RESULTS / name / "run.json").exists():
            suffix = "-restart"
            name += suffix
        path = RESULTS / name / "run.json"
        if not path.exists():
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "ml.training.train_fabric",
                    "--seed",
                    str(seed),
                    "--experiment",
                    exp,
                    "--batch",
                    str(config["batch"]),
                    "--epochs",
                    str(config["epochs"]),
                    "--workers",
                    str(config["workers"]),
                    *([f"--suffix={suffix}"] if suffix else []),
                ],
                check=True,
            )
        summary = read(path)
        args = yaml.safe_load((path.parent / "args.yaml").read_text())
        for key in (
            "imgsz",
            "batch",
            "epochs",
            "patience",
            "optimizer",
            "deterministic",
            "nms",
        ):
            if config[key] != args[key]:
                raise ValueError(f"{name}: settings differ for {key}")
        assert (
            summary["seed"] == seed
            and summary["pretrained_sha256"] == original["pretrained_sha256"]
        )
        runs.append(summary)
    run = provenance("python -m ml.training.repeat_fabric")
    score = {}
    for key in ("val_map", "val_map50"):
        values = [item[key] for item in runs]
        score[key] = {
            "values": values,
            "mean": statistics.mean(values),
            "sample_sd": statistics.stdev(values),
        }
    target = RESULTS / "fabric_seeds.json"
    save(
        target,
        {
            **run,
            "experiment": exp,
            "seeds": [r["seed"] for r in runs],
            "run_ids": [r["run_id"] for r in runs],
            **score,
        },
    )
    register(run, [target])
    log(
        run,
        f"Repeated {exp} for validation only; seed zero remains the deployment checkpoint. {score}",
    )


if __name__ == "__main__":
    repeat()
