"""Run the same release assertions as pytest, preserving both stitch criteria."""

import argparse

from backend.tests.test_fabric_parity import check_split
from backend.tests.test_stitch_parity import check_stitch
from ml.common import MODELS, RESULTS, provenance, read, register, save, sha


def main(record):
    if not __debug__:
        raise RuntimeError("The release checks require assertions")
    meta = provenance("python -m scripts.parity --record")
    selected = read(RESULTS / "fabric_selection.json")["selected"]
    graph = MODELS / "fabric.onnx"
    assert sha(graph) == read(RESULTS / "fabric_test_report.json")["onnx_sha256"]
    report = {
        **meta,
        "seed": 0,
        "split": "test",
        "fabric": check_split(selected, graph, "test"),
        "stitch": check_stitch(),
    }
    for module in ("fabric", "stitch"):
        config = read(MODELS / f"{module}_inference_config.json")
        report[module].update(
            onnx_sha256=config["sha256"],
            checkpoint_sha256=config["training"]["checkpoint_sha256"],
        )
    if record:
        dest = RESULTS / "parity.json"
        if dest.exists():
            raise FileExistsError(dest)
        save(dest, report)
        register(meta, [dest])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    main(parser.parse_args().record)
