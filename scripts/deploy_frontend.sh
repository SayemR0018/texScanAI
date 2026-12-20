#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/env.sh"
: "${VITE_API_BASE_URL:?Set VITE_API_BASE_URL to the deployed API origin}"
[[ "$VITE_API_BASE_URL" == https://* ]] || { echo 'Expected an HTTPS API origin.' >&2; exit 1; }
export VITE_API_BASE_URL
export VITE_SOURCE_URL=https://github.com/SayemR0018/texScanAI
cd frontend
npm run lint
npm run build
npm exec --yes --package=vercel@69.6.0 -- vercel deploy dist --prod
