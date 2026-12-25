"""Partition installed distributions by dependency closure, keeping serving torch-free."""
from importlib.metadata import distribution
from pathlib import Path

from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

seen = set()


def lock(file, roots, include=""):
    todo = roots.split()
    versions = {}
    while todo:
        name = canonicalize_name(todo.pop())
        if name in seen:
            continue
        seen.add(name)
        dist = distribution(name)
        versions[name] = dist.version.split("+")[0]
        for raw in dist.requires or ():
            req = Requirement(raw)
            if not req.marker or req.marker.evaluate():
                todo.append(req.name)
    lines = []
    for name, version in sorted(versions.items()):
        windows = name in {"pywin32", "pywinpty", "colorama", "tzdata", "pyreadline3"}
        lines.append(f"{name}=={version}" + ("; sys_platform == 'win32'" if windows else ""))
    Path(file).write_text(include + "\n".join(lines) + "\n")


if __name__ == "__main__" and "+cu128" not in distribution("torch").version:
    raise SystemExit("Wait for the reference CUDA build before regenerating pins.")

lock("requirements.txt", "fastapi uvicorn python-multipart pillow numpy onnxruntime pydantic-settings")
Path("requirements-torch.txt").write_text("".join(
    f"{name}=={distribution(name).version.split('+')[0]}\n" for name in ("torch", "torchvision")
))
lock("requirements-ml.txt", "torch torchvision ultralytics scikit-learn imagehash pandas matplotlib pyyaml onnx onnxscript",
     "-r requirements.txt\n")
lock("requirements-dev.txt", "pytest pytest-cov httpx nbclient ipykernel modal ruff pycocotools", "-r requirements-ml.txt\n")
