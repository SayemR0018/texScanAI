"""Measure process RSS while loading and running the released CPU ONNX models."""

import psutil
from PIL import Image

from ml.common import MODELS, RESULTS, ROOT, log, provenance, register, save, sha
from ml.inference.fabric import FabricDetector
from ml.inference.stitch import StitchClassifier

SAMPLES = ROOT / "frontend/public/samples"


def measure(name, build, pattern):
    proc = psutil.Process()
    proc.memory_full_info()
    baseline = proc.memory_info().rss
    model = build()
    loaded = proc.memory_info().rss
    peak = loaded
    times = []
    files = sorted(SAMPLES.glob(pattern))[:3]
    assert files, pattern
    for _ in range(3):
        for path in files:
            with Image.open(path) as image:
                model.predict(image)
            peak = max(peak, proc.memory_info().rss)
            times.append(path.name)
    return {
        "files": files[0].name + ".." + files[-1].name,
        "calls": len(times),
        "rss_before_load_mib": baseline / 2**20,
        "rss_after_load_mib": loaded / 2**20,
        "rss_peak_mib": peak / 2**20,
        "load_delta_mib": (loaded - baseline) / 2**20,
        "peak_delta_mib": (peak - baseline) / 2**20,
        "graph_bytes": (MODELS / f"{name}.onnx").stat().st_size,
        "graph_sha256": sha(MODELS / f"{name}.onnx"),
    }


def run():
    run_meta = provenance("python -m scripts.measure_memory")
    report = {
        **run_meta,
        "method": "psutil RSS on one process per model; 3 passes over 3 real samples; sequential ORT CPU session",
        "fabric": measure("fabric", FabricDetector, "BDFD9_*"),
        "stitch": measure("stitch", StitchClassifier, "[GK]_*.jpg"),
    }
    dest = RESULTS / "runtime_memory.json"
    save(dest, report)
    register(run_meta, [dest])
    log(
        run_meta,
        f"Runtime RSS: fabric load +{report['fabric']['load_delta_mib']:.1f} MiB, "
        f"peak +{report['fabric']['peak_delta_mib']:.1f} MiB; "
        f"stitch load +{report['stitch']['load_delta_mib']:.1f} MiB, "
        f"peak +{report['stitch']['peak_delta_mib']:.1f} MiB.",
    )
    print(report)


if __name__ == "__main__":
    run()
