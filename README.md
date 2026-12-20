# TexScan AI

AI-powered fabric and ready-made garment (RMG) research prototype. A fabric
inspector can upload a photograph, inspect localized findings, adjust the
confidence cutoff and download a machine-readable result. The goal is to aid
human review, not certify a production batch.

![Local inspection of a held-out BDFD9 frame](docs/screenshots/inspect-1440x900.png)

## Scope

- Module A detects **fabric surface** defects, not garment defects. It locates
  DropStitch, Hole, Horizontal LineMark, Knot, Oil Spot, Setup, Slub,
  Vertical LineMark and Yarn Dust.
- Module B targets **close-up sewing-stitch crops** from StitchingNet, not
  whole garments. The Raspberry Pi camera, eleven fabrics and single sewing
  machine constrain applicability. Training is separate from the detector;
  check `/api/health` for model availability.
- No verified open dataset was available here for missing buttons, button-hole
  defects, garment measurements or dimensions, or whole-garment defect
  localization. These are **not implemented**. They remain future work.

See [limitations](docs/LIMITATIONS.md) before interpreting results.

## System

```mermaid
flowchart LR
  A[BDFD9 v3] --> B[YOLO26 fine-tuning]
  C[StitchingNet] --> D[EfficientNet-B0 fine-tuning]
  B --> E[Validation selection]
  D --> E
  E --> F[ONNX export]
  F --> G[Held-out evaluation]
  G --> H[JSON reports and figures]
  F --> I[FastAPI with CPU ONNX Runtime]
  J[React and Vite browser] -->|Multipart upload| I
  I -->|JSON only| J
  H --> I
```

The trained detector, validation freeze and deployment graph are bound by
SHA-256. The API decodes images in memory, corrects orientation and maps
predictions back to the original oriented dimensions. Uploads are not saved
to the server. The training stack is not a runtime dependency.

## Measured results

<!-- generated:start -->
Fabric test: `fabric-E1-seed0`, scored by `bash scripts/evaluate_all.sh fabric` at `0f43cd31507933e84b086bfd8b16d8eeaaf9b805`.

| Experiment | Input | Epochs | Val mAP50 | Val mAP50-95 | Training (min) | CPU median (ms, validation) |
|---|---:|---:|---:|---:|---:|---:|
| fabric-E1-seed0 | 640 | 150 | 84.84% | 45.88% | 83.6 | 341.8 |
| fabric-E2-seed0 | 640 | 131 | 84.30% | 45.38% | 67.5 | 101.1 |
| fabric-E3-seed0 | 960 | 121 | 81.76% | 42.32% | 149.2 | 808.4 |

**142 test images, 162 targets**. 1,000 image resamples for 95% percentile intervals.

| Test metric | Estimate | Interval |
|---|---:|---:|
| mAP50 | 85.54% | 81.17% to 91.75% |
| mAP50-95 | 47.05% | 44.20% to 52.28% |

At the validation-selected confidence of 25%: precision 75.14%, recall 82.10%, F1 78.47%. 133 matches, 44 false positives and 29 misses. ONNX Runtime CPU (1 thread, forward only): median 381.1 ms, p95 400.0 ms.

StitchingNet: `stitch-b0-seed0` scored by `bash scripts/evaluate_all.sh stitch` at `a71391a26574c539c5b10fda81700accb3b978cf`. Training took 36.9 min. Best validation macro-F1 42.50% at epoch 23.

| Held-out fabrics (2,581 crops) | Estimate | Image bootstrap interval |
|---|---:|---:|
| Accuracy | 29.79% | 28.01% to 31.46% |
| Macro-F1 | 29.92% | 28.27% to 31.49% |

Majority baseline accuracy: 16.74%. Defect-vs-normal AUROC: 0.5768; multiclass ECE: 0.4570. **Normal recall was 0.00%. Do not use this classifier for pass/fail decisions.** [Full classifier report](docs/results/stitch_test_report.json).
<!-- generated:end -->

These are within-collection scores, not a guarantee on unseen factories.
See [experiment log](docs/EXPERIMENT_LOG.md), [protocol](docs/FABRIC_PROTOCOL.md),
[test report](docs/results/fabric_test_report.json), [confidence intervals](docs/results/fabric_per_class_ap.png)
and [failure examples](docs/results/fabric_failure_cases.png).

## Reproduction

Use Git Bash on Windows with Python 3.12, Node from `.nvmrc` and the
project-local tools. Review [hardware](docs/hardware.json) and
[data acquisition](docs/DATASETS.md) first. The dataset archives, raw
checkpoints and exported graph binaries are deliberately outside Git.
An existing evidence checkout does not contain the trained weights.
For an independent training run use a separate checkout with fresh run and
result directories. Preserve the reference reports; freeze guards refuse to
overwrite a previous model choice or score.

```bash
source scripts/env.sh
make setup
make data
python -m ml.training.train_fabric --benchmark
bash scripts/train_all.sh
python -m ml.training.train_fabric --freeze
python -m ml.training.compare_fabric
python -m ml.training.validate_fabric
bash scripts/evaluate_all.sh fabric
bash scripts/export_models.sh fabric
python -m ml.training.resolution_probe
python -m ml.training.train_stitch --batch 24 --workers 1
bash scripts/evaluate_all.sh stitch
bash scripts/export_models.sh stitch
python -m scripts.landing
python -m scripts.notebooks results
```

To verify the committed reports, run `python -m scripts.verify_results --committed`
in a full clone. To regenerate the measured table run `python -m scripts.render_results`.
Local fabric inference with a staged export:

```bash
source scripts/env.sh
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
```

In another Git Bash terminal:

```bash
source scripts/env.sh
curl -sS http://127.0.0.1:8000/api/health
curl -sS -F 'file=@backend/tests/data/BDFD9_0339.webp' http://127.0.0.1:8000/api/v1/fabric/detect
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open `http://127.0.0.1:5173/inspect`. With both servers running, use
`npm run build` and `npm run e2e` in `frontend`. From the root with the
training environment and local checkpoints, run `python -m pytest -q backend/tests`.
See [API](docs/API.md) and [deployment prerequisites](docs/BLOCKERS.md).
No public application deployment is claimed.

## Project guide

With both releases staged, `make dev` starts both local servers. Stop them
before launching another copy. `make test` expects both running plus the
training artifacts and Playwright Chromium; use `npm --prefix frontend exec
-- playwright install chromium` if necessary. `make train-fabric ARGS="--experiment E1 --batch 8"`
trains the primary candidate, not all candidates. `make train-stitch` runs
both fine-tuning phases. `make evaluate` and `make export` handle both
frozen releases. Dataset download and installation times depend on the
network. Training timings and inference latency are measured above.

- [Academic report](docs/REPORT.md) and [viva Q&A](docs/VIVA_QA.md)
- [Fabric model card](docs/MODEL_CARD_fabric.md) and [stitch model card](docs/MODEL_CARD_stitch.md)
- [Deployment](docs/DEPLOYMENT.md) and [actual local evidence](docs/DEPLOYMENT_EVIDENCE.md)
- [Results notebook](notebooks/02_results_walkthrough.ipynb) and [screenshots](docs/screenshots)

## Data, acknowledgements and license

- Nath et al., [BDFD9 v3](https://doi.org/10.17632/z49cc7zvfc.3),
  CC BY 4.0. The screenshots show test photos with model annotations.
  [Official split audit](docs/DATA_AUDIT.md).
- Jung and Kim, [StitchingNet](https://doi.org/10.17632/6tdthsjgfc.1),
  CC BY-NC 4.0, non-commercial coursework only.
  [Whole-fabric split audit](docs/DATA_AUDIT_stitching.md).
- Thanks to the dataset authors, Ultralytics, PyTorch, torchvision and
  ONNX Runtime contributors. [AGPL-3.0](LICENSE) covers the code;
  [third-party terms](THIRD_PARTY_NOTICES.md) still apply.