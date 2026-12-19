"""Compare validation recall by object area without changing the frozen choice."""

from ml.common import FABRIC, RESULTS, RUNS, log, provenance, read, register, save, sha
from ml.evaluation.detection import rankings
from ml.evaluation.error_analysis import errors
from ml.training.compare_fabric import checkpoint
from ml.training.validate_fabric import detector_records


def probe():
    run = provenance("python -m ml.training.resolution_probe")
    selection = read(RESULTS / "fabric_selection.json")
    profiles = read(RESULTS / "fabric_comparison.json")["candidates"]
    hashes = {p["run_id"]: p["onnx_sha256"] for p in profiles}
    audit = read(RESULTS / "fabric_audit.json")
    threshold = 0.25
    rows = {}
    for candidate in selection["candidates"]:
        name = candidate["run_id"]
        graph = checkpoint(candidate).with_suffix(".onnx")
        if sha(graph) != hashes[name]:
            raise ValueError(f"Unverified comparison graph for {name}")
        records = detector_records(
            graph,
            audit["names"],
            FABRIC / "BDFD9_v3/valid/images",
            RUNS / name / "validation_predictions" / hashes[name][:16],
        )
        if len(records) != audit["split"]["valid"]:
            raise ValueError("Incomplete validation split")
        by_area = errors(records, audit["names"], threshold)["recall_by_area"]
        pooled, classes = rankings(records, len(audit["names"]))
        rows[candidate["experiment"]] = {
            "run_id": name,
            "onnx_sha256": hashes[name],
            "overall": pooled.metrics(threshold),
            "area": by_area,
            "classes": {
                label: r.metrics(threshold)
                for label, r in zip(audit["names"], classes, strict=True)
            },
        }
        print(name, by_area, flush=True)
    dest = RESULTS / "fabric_resolution_probe.json"
    save(
        dest,
        {
            **run,
            "split": "valid",
            "threshold": threshold,
            "iou": 0.5,
            "experiments": rows,
        },
    )
    register(run, [dest])
    log(
        run,
        f"Validation resolution probe at common confidence {threshold}. "
        "[Bucket and class recall](results/fabric_resolution_probe.json). Selection unchanged.",
    )


if __name__ == "__main__":
    probe()
