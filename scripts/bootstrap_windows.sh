#!/usr/bin/env bash
# Git Bash bootstrap when Make or the requested Node release is absent.
set -euo pipefail
source "$(dirname "$0")/env.sh"
if ! command -v make >/dev/null; then
  curl -fsSL --retry 3 'https://community.chocolatey.org/api/v2/package/make/4.4.1' -o .cache/make.zip
  py -3.12 -m zipfile -e .cache/make.zip .cache/make
fi
if [[ "$(node -v 2>/dev/null || true)" != "v$(cat .nvmrc)" ]]; then
  release="v$(cat .nvmrc)"
  file="node-$release-win-x64.zip"
  curl -fsSL --retry 3 "https://nodejs.org/dist/$release/$file" -o ".cache/$file"
  curl -fsSL --retry 3 "https://nodejs.org/dist/$release/SHASUMS256.txt" -o .cache/SHASUMS256.txt
  (cd .cache; grep " $file\$" SHASUMS256.txt | sha256sum -c -)
  py -3.12 -m zipfile -e ".cache/$file" .cache
fi
make --version
node -v
