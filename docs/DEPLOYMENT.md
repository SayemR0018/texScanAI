# Deployment runbook

**No public application verified.** Use the machine with the evaluated
local artifacts, not a source-only checkout. Both ONNX files are deliberately
ignored. `bash scripts/export_models.sh` checks both digests before
staging. Do not upload training data, credentials or raw checkpoints.

## Windows operator steps (pending account and budget approval)

In a private PowerShell session, confirm the workspace, non-commercial
rights, allowed usage and a spending limit. Use the prepared development
venv, not the runtime-only venv. Supply actual origins when prompted; do
not copy sign-in material into version control, chat or public build variables.

```powershell
Set-Location -LiteralPath 'D:\Projects\TexScan AI'
. '.\scripts\env.ps1'
& '.\.venv\Scripts\modal.exe' token new --verify
& '.\.venv\Scripts\modal.exe' secret create texscan-settings 'ALLOWED_ORIGINS=http://127.0.0.1:5173' 'MAX_UPLOAD_MB=10'
& '.\scripts\deploy.ps1' -Target Backend
$env:VITE_API_BASE_URL = (Read-Host 'Actual HTTPS API origin').TrimEnd('/')
& '.\scripts\deploy.ps1' -Target Frontend
$env:TEXSCAN_FRONTEND_URL = (Read-Host 'Actual HTTPS frontend origin').TrimEnd('/')
# In Modal, edit texscan-settings: set ALLOWED_ORIGINS to this exact frontend origin.
& '.\scripts\deploy.ps1' -Target Backend
& '.\.venv\Scripts\python.exe' -B -m scripts.smoke_test --url "$env:VITE_API_BASE_URL" --origin "$env:TEXSCAN_FRONTEND_URL" --record
npm.cmd --prefix 'frontend' run e2e
```

If `texscan-settings` already exists, edit it instead of creating another.
Use the provider's interactive sign-in and verify the intended account and
project before confirming the frontend deploy. Stop on any failure. Keep
provider logs and new evidence clearly separate from the frozen local study;
new quantitative claims require a new freeze.

## Modal and Vercel

From Git Bash, confirm the intended workspace, compute allowance and exact
frontend origin. Authenticate locally, not through chat. The settings secret
is distinct from the developer's Modal token. If the static project does
not yet have an assigned domain, start with the local frontend origin,
then edit **only** `ALLOWED_ORIGINS` in the Modal secret to the actual
assigned production origin and redeploy the API.

```bash
source scripts/env.sh
modal token new --verify
modal secret create texscan-settings ALLOWED_ORIGINS=http://127.0.0.1:5173 MAX_UPLOAD_MB=10
bash scripts/deploy_backend_modal.sh
read -r -p 'API HTTPS origin: ' VITE_API_BASE_URL
export VITE_API_BASE_URL
bash scripts/deploy_frontend.sh
read -r -p 'Static HTTPS origin: ' TEXSCAN_FRONTEND_URL
export TEXSCAN_FRONTEND_URL
# Update texscan-settings in the Modal workspace to the exact static origin.
bash scripts/deploy_backend_modal.sh
python -m scripts.smoke_test --url "$VITE_API_BASE_URL" --origin "$TEXSCAN_FRONTEND_URL" --record
npm --prefix frontend run e2e
```

Use a linked Vercel CLI session or `VERCEL_TOKEN` in the shell. The static
build includes client-side routing rewrites. Only `VITE_` public settings
may enter browser code. Re-run the same scripts after source changes.
For rollback, build from a separate checkout of a previously verified
revision with its matching saved ONNX exports; redeploy both, repeat
verification and preserve the deployment IDs. Do not assume a paid
one-click rollback feature. Public verification requires the saved smoke
report, actual container startup logs for cold samples, HTTP CORS responses
and public Playwright results. An idle gap alone cannot prove a cold start.

## Cost and limits

- Check [Modal pricing](https://modal.com/pricing) and actual workspace
  billing before running. A container cap is not a spending cap.
- CPU only, configured to scale to zero after idle, no persistent image storage. The
  app limits uploads to 10 MiB by default and times out the function after
  120 seconds. Check the current [HTTP limit](https://modal.com/docs/guide/webhook-timeouts)
  before deployment.
- Check [Render eligibility and limits](https://render.com/docs/free).
  A source-only Docker build cannot load the ignored models. Build locally
  with `docker build -f deploy/Dockerfile.backend -t texscan-api .`, test
  peak memory under the target CPU quota, and use an approved image registry
  only if viable. Replace `${TEXSCAN_IMAGE}` in the Render template with
  that actual image reference before submitting. Docker was unavailable;
  free-tier viability remains unverified.
- Hugging Face Docker Spaces are not assumed to be available. Check the
  account plan before creating a paid Space. Static hosting cannot execute
  this Python service.
