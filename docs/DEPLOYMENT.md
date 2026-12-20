# Deployment runbook

**Not deployed.** Use the machine with the evaluated local artifacts, not a
source-only checkout. The two ONNX files together exceed the project Git
size budget. `bash scripts/export_models.sh` checks both digests before
staging. Do not upload training data, credentials or raw checkpoints.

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
python scripts/smoke_test.py --url "$VITE_API_BASE_URL" --origin "$TEXSCAN_FRONTEND_URL" --idle-seconds 360
npm --prefix frontend run e2e
```

Use a linked Vercel CLI session or `VERCEL_TOKEN` in the shell. The static
build includes client-side routing rewrites. Only `VITE_` public settings
may enter browser code. Re-run the same scripts after source changes.
For rollback, build from a separate checkout of a previously verified
revision with its matching saved ONNX exports; redeploy both, repeat
verification and preserve the deployment IDs. Do not assume a paid
one-click rollback feature. Public verification requires the saved smoke
report, actual container startup logs for cold samples, curl CORS responses
and public Playwright results. An idle gap alone cannot prove a cold start.

## Cost and limits

- [Modal Starter](https://modal.com/pricing) lists $30 monthly credit.
  Confirm actual workspace credit and billing before running. At the listed
  CPU and RAM unit rates, one illustrative hour per month at the configured
  request costs `3600 * (2 * 0.0000131 + 3 * 0.00000222)` USD before credits,
  not including additional usage, storage, bursts or network. This is a
  scenario, not a measured bill. A container cap is not a spending cap.
- CPU only, scales to zero after idle, no persistent image storage. The
  app limits uploads to 10 MiB by default and times out the function after
  120 seconds. Modal's [HTTP limit](https://modal.com/docs/guide/webhook-timeouts)
  is 150 seconds; redirects are unsuitable for cross-origin uploads.
- [Render Free](https://render.com/docs/free) uses ephemeral storage,
  spins down after 15 idle minutes and can take about a minute to wake.
  A source-only Docker build cannot load the ignored models. Build locally
  with `docker build -f deploy/Dockerfile.backend -t texscan-api .`, test
  peak memory under the target CPU quota, and use an approved image registry
  only if viable. Replace `${TEXSCAN_IMAGE}` in the Render template with
  that actual image reference before submitting. Docker was unavailable;
  free-tier viability remains unverified.
- Hugging Face Docker Spaces are not assumed to be available. Check the
  account plan before creating a paid Space. Free CPU hardware can sleep
  after 48 hours idle. Static hosting cannot execute this Python service.
