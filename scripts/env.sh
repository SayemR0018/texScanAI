#!/usr/bin/env bash
cd "$(dirname "${BASH_SOURCE[0]}")/.."
root="$(pwd)"
if command -v cygpath >/dev/null; then root="$(cygpath -m "$root")"; fi
export PATH="$PWD/.venv/Scripts:$PWD/.venv/bin:$PWD/.cache/node-v26.15.1-win-x64:$PWD/.cache/make/tools/install/bin:$PATH"
export PATH="$PWD/.cache/ripgrep-15.1.0-x86_64-pc-windows-msvc:$PATH"
export UV_CACHE_DIR="$root/.cache/uv" PIP_CACHE_DIR="$root/.cache/pip" npm_config_cache="$root/.cache/npm"
export YOLO_CONFIG_DIR="$root/.cache/yolo" TORCH_HOME="$root/.cache/torch" MPLCONFIGDIR="$root/.cache/mpl"
export PLAYWRIGHT_BROWSERS_PATH="$root/.cache/browsers" JUPYTER_CONFIG_DIR="$root/.cache/jupyter"
export MODAL_CONFIG_PATH="${MODAL_CONFIG_PATH:-$root/.modal.toml}"
export TEMP="$root/.cache/tmp" TMP="$root/.cache/tmp" TMPDIR="$root/.cache/tmp"
export PYTHONUTF8=1 PYTHONPATH="$root" CUBLAS_WORKSPACE_CONFIG=:4096:8
mkdir -p .cache/tmp ml/{checkpoints,runs,datasets/raw} deploy/models docs/{screenshots,results}
