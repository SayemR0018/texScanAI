"""CPU-only web service. Do not mount datasets, training code or developer caches."""

from importlib import import_module
from pathlib import Path

import modal

ROOT = Path(__file__).resolve().parents[1]
app = modal.App("texscan-ai")
image = (
    modal.Image.debian_slim(python_version="3.12")
    .uv_pip_install(requirements=[str(ROOT / "requirements.txt")])
    .add_local_dir(
        ROOT / "backend/app", "/root/backend/app", ignore=["**/__pycache__/**"]
    )
    .add_local_dir(
        ROOT / "ml/inference", "/root/ml/inference", ignore=["**/__pycache__/**"]
    )
    .add_local_file(ROOT / "ml/common.py", "/root/ml/common.py")
    .add_local_dir(ROOT / "deploy/models", "/root/deploy/models")
)


@app.function(
    image=image,
    cpu=2,
    memory=3072,
    min_containers=0,
    max_containers=1,
    scaledown_window=300,
    timeout=120,
    secrets=[
        modal.Secret.from_name(
            "texscan-settings", required_keys=["ALLOWED_ORIGINS", "MAX_UPLOAD_MB"]
        )
    ],
)
@modal.concurrent(max_inputs=2)
@modal.asgi_app()
def web():
    return import_module("backend.app.main").app
