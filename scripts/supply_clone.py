"""Supply only the two verified ONNX files to a new in-project test clone."""

import argparse
import shutil

from ml.common import MODELS, RESULTS, ROOT, read, sha


def supply(directory):
    destination = (ROOT / directory).resolve()
    if (
        not destination.is_relative_to(ROOT / ".cache")
        or not (destination / ".git").is_dir()
    ):
        raise ValueError("Expected a separate verification clone under .cache")
    for name in ("fabric", "stitch"):
        source = MODELS / f"{name}.onnx"
        target = (destination / "deploy/models" / source.name).resolve()
        if not target.is_relative_to(destination) or target.exists():
            raise ValueError("Refusing to overwrite an existing model")
        report = f"{name}_test_report.json"
        digest = sha(source)
        if (
            digest != read(RESULTS / report)["onnx_sha256"]
            or digest != read(target.parent / report)["onnx_sha256"]
        ):
            raise ValueError("The supplied graph differs from the verified report")
        shutil.copyfile(source, target)
        if sha(target) != digest:
            raise RuntimeError("Copy verification failed")
        print("Verified", target.name, target.stat().st_size, "bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory")
    supply(parser.parse_args().directory)
