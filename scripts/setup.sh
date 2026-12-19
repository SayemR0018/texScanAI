#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
if [[ ! -f .venv/pyvenv.cfg ]]; then
  if command -v py >/dev/null; then py -3.12 -m venv .venv; else python3.12 -m venv .venv; fi
fi
python -c 'import sys;assert sys.prefix != sys.base_prefix and sys.version_info[:2] == (3,12)'
if [[ "$(node -v)" != "v$(cat .nvmrc)" ]]; then
  echo "Select Node $(cat .nvmrc) before setup." >&2
  exit 1
fi
index=cpu
if nvidia-smi >/dev/null 2>&1; then index=cu128; fi
pip=(python -m pip)
if command -v uv >/dev/null; then pip=(uv pip); fi
"${pip[@]}" install --index-url "https://download.pytorch.org/whl/$index" -r requirements-torch.txt
"${pip[@]}" install -r requirements-dev.txt
python -m pip check
python -c 'import torch,torchvision,ultralytics,onnxruntime; print(torch.__version__,torchvision.__version__,ultralytics.__version__,onnxruntime.__version__,torch.cuda.is_available())'
npm --prefix frontend ci
