"""Isolated release measurements; no model selection or test images."""

import argparse
import json
import subprocess
import sys
from time import perf_counter

import numpy as np
import psutil
from PIL import Image

from ml.common import (
    FABRIC,
    MODELS,
    RESULTS,
    ROOT,
    STITCH,
    log,
    provenance,
    read,
    register,
    save,
    sha,
)
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

WARMUP = 5
REPEATS = 30


def peak_rss(proc):
    if sys.platform == "win32":
        return proc.memory_info().peak_wset
    import resource

    return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * (
        1 if sys.platform == "darwin" else 1024
    )


def measure(name):
    if name == "fabric":
        files = sorted(
            p
            for p in (FABRIC / "BDFD9_v3/valid/images").iterdir()
            if p.suffix.lower() in {".jpg", ".webp", ".png", ".jpeg"}
        )[:3]
        build = FabricDetector
    else:
        codes = read(STITCH / "splits.json")["fabrics"]["valid"]
        files = sorted(
            p
            for code in codes
            for p in (STITCH / "StitchingNet").glob(f"{code}.*/*/*.jpg")
        )[:3]
        build = StitchClassifier
    if len(files) != 3:
        raise RuntimeError("Validation images required")
    proc = psutil.Process()
    baseline = proc.memory_info().rss
    start = perf_counter()
    model = build()
    load_ms = (perf_counter() - start) * 1000
    loaded = proc.memory_info().rss
    times = []
    for i in range(WARMUP + REPEATS):
        with Image.open(files[i % len(files)]) as image:
            result = model.predict(image)
        if i >= WARMUP:
            times.append(result["inference_ms"])
    peak = peak_rss(proc)
    return {
        "files": [p.name for p in files],
        "threads": model.session.get_session_options().intra_op_num_threads,
        "warmup": WARMUP,
        "calls": len(times),
        "forward_ms": times,
        "median_ms": float(np.median(times)),
        "p95_ms": float(np.percentile(times, 95)),
        "load_ms": load_ms,
        "rss_before_load_mib": baseline / 2**20,
        "rss_after_load_mib": loaded / 2**20,
        "rss_peak_mib": peak / 2**20,
        "load_delta_mib": (loaded - baseline) / 2**20,
        "peak_delta_mib": (peak - baseline) / 2**20,
        "graph_bytes": (MODELS / f"{name}.onnx").stat().st_size,
        "graph_sha256": sha(MODELS / f"{name}.onnx"),
    }


def run(record):
    dest = RESULTS / "runtime_memory.json"
    if record and dest.exists():
        raise FileExistsError(f"{dest.name} already recorded. Omit --record.")
    run_meta = provenance("python -m scripts.measure_memory --record")
    report = {
        **run_meta,
        "method": "Fresh interpreter per model, sequential ORT CPU, batch one, cycling three validation images. Forward only. Process lifetime high-water RSS includes imports, load, decoding and inference. Deltas relative to pre-load current RSS.",
        "platform": sys.platform,
    }
    for name in ("fabric", "stitch"):
        raw = subprocess.check_output(
            [sys.executable, "-B", "-m", "scripts.measure_memory", "--worker", name],
            text=True,
            cwd=ROOT,
        )
        entry = report[name] = json.loads(raw)
        print(name, {k: v for k, v in entry.items() if k != "forward_ms"})
    if not record:
        return
    save(dest, report)
    register(run_meta, [dest])
    log(
        run_meta,
        f"Runtime RSS: fabric load +{report['fabric']['load_delta_mib']:.1f} MiB, "
        f"peak +{report['fabric']['peak_delta_mib']:.1f} MiB; "
        f"stitch load +{report['stitch']['load_delta_mib']:.1f} MiB, "
        f"peak +{report['stitch']['peak_delta_mib']:.1f} MiB.",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--worker", choices=["fabric", "stitch"])
    group.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(measure(args.worker)))
    else:
        run(args.record)
