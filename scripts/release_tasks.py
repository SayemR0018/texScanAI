"""PowerShell-friendly task entry points; reading evidence is the default."""

import argparse
import shutil
import subprocess
import sys

from ml.common import MODELS, RESULTS, ROOT, RUNS, read, sha


def execute(module, *args):
    subprocess.run([sys.executable, "-B", "-m", module, *args], cwd=ROOT, check=True)


def stage(module):
    config = read(MODELS / f"{module}_inference_config.json")
    path = RESULTS / f"{module}_test_report.json"
    report = read(path)
    if (
        report["onnx_sha256"] != config["sha256"]
        or config["version"] != report["run_id"]
    ):
        raise ValueError("Report and release identity differ")
    graph = RUNS / report["run_id"] / "weights/best.onnx"
    target = MODELS / f"{module}.onnx"
    if not target.is_file():
        if not graph.is_file() or sha(graph) != report["onnx_sha256"]:
            raise ValueError(f"Missing or changed evaluated export: {graph}")
        shutil.copyfile(graph, target)
    if sha(target) != report["onnx_sha256"]:
        raise ValueError(f"Wrong staged graph: {target}")
    shutil.copyfile(path, MODELS / path.name)
    print(module, sha(target), target.stat().st_size, "bytes")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "task",
        choices=["verify", "stage", "evaluate", "train-candidates"],
        nargs="?",
        default="verify",
    )
    parser.add_argument(
        "module", choices=["all", "fabric", "stitch"], nargs="?", default="all"
    )
    parser.add_argument("--confirmed-training", action="store_true")
    opts = parser.parse_args()
    modules = ("fabric", "stitch") if opts.module == "all" else (opts.module,)
    if opts.task == "train-candidates":
        if not opts.confirmed_training or (RESULTS / "fabric_selection.json").exists():
            parser.error(
                "Training requires approval and a new, empty evidence directory."
            )
        for name, batch in (("E1", "8"), ("E2", "8"), ("E3", "3")):
            execute(
                "ml.training.train_fabric",
                "--experiment",
                name,
                "--batch",
                batch,
                "--workers",
                "0",
            )
        return
    for module in modules:
        if opts.task == "stage":
            stage(module)
        elif opts.task == "evaluate":
            execute("ml.evaluation.evaluate_" + module)
    execute("scripts.verify_results")


if __name__ == "__main__":
    main()
