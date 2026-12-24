# TexScan AI — Paper Task: Complete Handoff for the Next Agent

> Read this whole file before touching anything. It contains the original
> task spec, everything already produced, every trap, and the exact
> remaining work. Source of truth for "what exists" is the repo itself —
> verify before trusting this file.

---

## 1. The project (what TexScan AI is)

**Repo:** `D:\Projects\TexScan AI` — https://github.com/SayemR0018/texScanAI
(Apache-style university ML + full-stack project; pushed to `main` @
`52c2de4`.)

A two-module fabric inspection system built **entirely on public data**:

- **Fabric surface defect detector** — YOLO26s (Ultralytics 8.4.250,
  NMS-free end-to-end head), COCO-pretrained, fine-tuned on **BDFD9 v3**
  (Mendeley Data, DOI 10.17632/z49cc7zvfc.3, **CC BY 4.0**): 1,088 phone
  photos of knit/woven fabric from 4 Bangladeshi garment factories, 9
  defect classes (DropStitch, Hole, Horizontal LineMark, Knot, Oil Spot,
  Setup, Slub, Vertical LineMark, Yarn Dust). Official split 726/220/142.
- **Stitch defect classifier** — EfficientNet-B0 ImageNet-pretrained,
  two-phase fine-tune on **StitchingNet** (Mendeley Data, DOI
  10.17632/6tdthsjgfc.1, **CC BY-NC 4.0**): 14,565 224×224 crops, 11
  classes (Normal + 10 defects), 11 fabric–thread combinations from one
  sewing machine. We built a **fabric-disjoint split**: train A,B,C,D,E,H,J
  (9,418) / valid F,I (2,566) / test G,K (2,581).
- **Serving** — both exported to ONNX (`deploy/models/fabric.onnx`
  38.1 MB, `deploy/models/stitch.onnx` 16.1 MB), PyTorch↔ONNX parity
  verified, served by a **stateless FastAPI** backend (no image
  retention) + React/Vite frontend with IndexedDB history.

All numbers in the paper come from `docs/results/*.json` (test reports,
audits, comparisons, operating points, bootstrap CIs) and
`docs/DEPLOYMENT_EVIDENCE.md`. Dataset files live in `ml/datasets/`
(gitignored); ONNX weights in `deploy/models/` (gitignored but present
locally).

### Headline results (already verified, do not recompute)

| | Fabric detector (142 test imgs, 162 inst.) | Stitch classifier (2,581 test crops) |
|---|---|---|
| Metric | mAP50 **0.8554** [0.8117, 0.9175]; mAP50-95 **0.4705** [0.4420, 0.5228] (image bootstrap, 1000 resamples, seed 0) | acc **0.2979** [0.2801, 0.3146]; macro-F1 **0.2992** [0.2827, 0.3149] |
| At frozen τ | τ=0.25 → P 0.7514 / R 0.8210 / F1 0.7847 (133 TP, 44 FP, 29 FN) | τ=0.3038 (val 20th pct.) → coverage 0.918, retained acc 0.314 |
| Key failure | Hole weakest class (AP50 0.568); recall 0/2 on <0.1%-area targets | **Normal recall 0/432**; binary defect recall 0.9977 but AUROC 0.5768; ECE 0.457 |
| Latency | ORT CPU fwd-only median **381 ms**, p95 400 ms | median **25.8 ms**, p95 31.2 ms |
| Confusion | **ZERO** Hole↔DropStitch swaps (errors are FP/FN vs background only) | Normal row fully misclassified |

### Environment (verified)

Windows 11, bash shell. Python 3.12.3 `.venv` (`source scripts/env.sh`
first). torch 2.11.0+cu128, ultralytics 8.4.250, onnxruntime 1.32.0,
onnx 1.24.0, matplotlib 3.11.2, Pillow, psutil. Node 26.15.1, Vite 8.4.4.
GPU: RTX 3050 Laptop 4GB (training done). Disk ~18 GB free.
**`rg` is NOT on PATH** — use the `grep`/`find_file_by_name` tools or
`git-bash grep`. Tectonic 0.17 binary at `.cache/tectonic/tectonic.exe`
(project-local, verified working with IEEEtran + BibTeX).

---

## 2. THE TASK YOU WERE GIVEN (paper spec — condensed)

Write a **submission-quality IEEEtran LaTeX research paper** in
`paper/` with NON-NEGOTIABLE honesty rules:

1. Every number must come from a real repo artifact via a generation
   script — no hand-typed numbers, no rounding up.
2. Every citation verified to exist (DOI/arXiv/publisher).
3. No SOTA claims; compare only inside-repo under same protocol.
4. No novelty claims the repo doesn't support (audit first).
5. Report CIs; don't call small-sample results "significant".
6. Missing data → list in BLOCKERS.md, don't fabricate.
7. Original prose only.

Required deliverables: `main.pdf`, `main.tex`+`sections/`, `references.bib`,
`figures/`+`tables/` generation scripts, `AUDIT.md`, `NOVELTY.md`,
`REFERENCE_CHECK.md`, `CLAIMS_EVIDENCE.md`, `QA_REPORT.md`,
`REVIEW_SIMULATION.md`, `BLOCKERS.md` (if needed), arXiv zip, `README.md`,
commit on branch `paper`. 10 specified figures, 10 specified tables,
~8 body pages + refs + appendix, three honest title candidates, full
verification passes (number audit, citation audit, compile clean,
simulated peer review, reproducibility `make paper`).

---

## 3. WHAT WAS DONE (verify each exists)

All under `paper/` on branch **`paper`** (untracked files; last commit
`71c5c5c` contains the new artifact JSONs + scripts).

### 3.1 `paper/AUDIT.md` — complete
Trained runs table (E1/E2/E3 seeds, epochs, wall times, val metrics,
AdamW auto lr 7.69e-4), test evaluations (single each), parity/smoke
evidence, audit findings, and an honest "Missing or weak" list (single
seed, no ablations, no serverless deploy, small test set, CC BY-NC, etc.).

### 3.2 `paper/NOVELTY.md` — complete
7 candidate contributions with verdicts. Paper claims = 5 supported
items only: (a) leakage-controlled pipeline, (b) class↔factory↔device
confounding quantification, (c) grouped-holdout negative result,
(d) detector error localization incl. Hole ambiguity-as-FP and tiny-object
misses, (e) CPU serving path w/ parity. Orientation-ablation and
leaky-vs-grouped comparisons are explicitly NOT claimed (never run).

### 3.3 `paper/references.bib` — 53 verified references
Verified via Crossref/DataCite/arXiv APIs + venue HTTP checks (raw JSON in
`paper/references_verification/`). Corrections made during verification:
RT-DETR DOI, Ishakian IC2E DOI, Hendrycks arXiv ID, Kaufman author list.
`REFERENCE_CHECK.md` has the full per-reference table + dropped refs.
DOI-verifiable fabric/stitch refs: BDFD9, StitchingNet data+paper,
Jung JCDE, AITEX (Silvestre), MVTec, PatchCore, surveys (Kumar/Ngan/Hanbay),
YOLOv8/v10/v11 sewing papers, Ultralytics YOLO26 docs, ONNX Runtime.

### 3.4 Generation pipeline (all numbers artifact-sourced)
- `paper/tables/make_tables.py` — reads `docs/results/*.json`,
  `ml/datasets/stitchingnet/splits.json`, `DEPLOYMENT_EVIDENCE.md` inline
  JSON, `docs/results/lighthouse.json`, `fabric-E1-seed0/args.yaml`,
  `stitch-b0-seed0/{run,args}.json`, `paper/AUDIT.md` (AdamW lr regex),
  E1/E2/E3 `run.json`s → emits `tables/tab_*.tex` (11 tables) +
  `tables/macros.tex` (**106 `\Num*` macros**). Every prose number uses a
  macro so `audit_claims.py` can trace macro→artifact.
- `paper/figures/make_figures.py` — 9 vector PDFs: fig1 arch, fig2 pipeline,
  fig3 fabric class dist, fig4 stitch split design, fig5 training curves
  (from committed `results.csv`), fig6 normalized confusion matrices,
  fig7 per-class AP + bootstrap CI bars, fig8 qualitative (real preds/GT
  from `docs/results/qualitative_predictions.json` + committed
  `frontend/public/samples/` images), fig9 params/latency/mAP trade-off.
- `paper/tools/audit_claims.py` → `paper/CLAIMS_EVIDENCE.md`: maps every
  `\Num*` use to its artifact, lists bare numeric literals for review,
  flags missing macros/files. Last run: 95 macros used, 2 undefined
  (SeedTwo* — guarded, OK), 87 bare numbers reviewed (all identifiers/
  config, e.g. "7535HS", "2.11.0", "CC BY 4.0").

### 3.5 LaTeX source — all sections written
`main.tex` (IEEEtran conf, xurl+array added) + `sections/`:
abstract, introduction (5 contribution bullets), related_work (5
subsections), data (both datasets + protocol + scope), methods (detector,
classifier, inference, system), setup (env, candidates, metrics),
results (all tables/figures placed), analysis, limitations (10 bullets),
ethics/reproducibility, conclusion, acknowledgements, appendix
(hyperparams table, app screenshot `../docs/screenshots/inspect-1440x900.png`,
repro checklist). Title (current, maybe shorten):
"TexScan AI: Leakage-Controlled Evaluation and CPU Deployment of Fabric
Surface Defect Detection and Stitch Defect Classification on Small
Public Datasets". `\author` is a placeholder — USER MUST FILL.
`\PaperCommit` = `71c5c5c`.

### 3.6 Build state
`paper/main.pdf` exists (~1.6 MB, 10 pages) built via
`cd paper && ../.cache/tectonic/tectonic.exe --keep-logs main.tex`.
Clean: 0 undefined refs/cites, 53/53 bib cited, only ~2–3pt overfulls.
NOTE: PDF was built before final macro-substitution edits — REBUILD.

### 3.7 New committed artifacts (commit `71c5c5c` on `paper` branch)
- `docs/results/runtime_memory.json` — RSS: fabric +47.7 MiB load /
  +225.8 peak; stitch +17.4 / +43.2 (`scripts/measure_memory.py`)
- `docs/results/qualitative_predictions.json` — released-ONNX preds+GT
  on 12 committed sample images (`scripts/qualitative_predictions.py`)
- `docs/results/lighthouse.json` — perf 0.71/a11y 1.0/bp 1.0/seo 0.83
- `docs/results/fabric-E1-seed1-restart/` — seed-1 val replay
  (143 ep, best 113, val mAP50-95 0.44902)

---

## 4. WHAT REMAINS (in order)

1. **Investigate `fabric-E1-seed2`.** It was started 2026-12-20 ~17:22 UTC
   (RTX 3050, 150 ep, ~75 min). `.cache/validation-repeats.log` ends with a
   completed validation line but `docs/results/fabric-E1-seed2/` has NO
   run.json and no python.exe is running. Check Ultralytics `runs/` dir
   for the run; if it completed, produce `run.json`/`args`/`results.csv`
   artifacts per repo protocol (`ml.training` helpers auto-log to
   EXPERIMENT_LOG + results_manifest). Seed repeats are
   **validation-only** — never touch test or the frozen E1 checkpoint.
   When `run.json` exists, `\NumSeedTwoValMap`/`\NumSeedTwoEpochs` macros
   auto-populate on next `make_tables.py` run (prose in setup.tex is
   `\ifdefined`-guarded).
2. **Regenerate everything** (after any artifact change):
   ```
   python paper/tables/make_tables.py
   python paper/figures/make_figures.py
   cd paper && ../.cache/tectonic/tectonic.exe --keep-logs main.tex
   python paper/tools/audit_claims.py
   ```
   Confirm: zero undefined refs/cites, overfulls ≤ ~3pt, page count sane.
3. **Write `paper/QA_REPORT.md`** — log: number-audit output, citation
   audit (53 refs, all verified), compile pass summary (tectonic 0.17,
   passes, fonts embedded via xdvipdfmx), page-limit check (~10 pages),
   originality statement.
4. **Write `paper/BLOCKERS.md`** — public deployment blocked (no Modal
   credentials; only local smoke exists — paper correctly claims local
   only); no leaky-vs-grouped stitch split ablation; no orientation
   augmentation ablation; seed-2 pending; no per-image stitch failure
   gallery (confusion only).
5. **arXiv zip** — zip paper sources (main.tex, sections/, references.bib,
   figures/, tables/ incl. .py+.tex, README, AUDIT, NOVELTY, CLAIMS_EVIDENCE,
   REFERENCE_CHECK, STATUS?) — exclude build/, *.aux/.log/.bbl/.out/.xdv.
6. **Commit `paper/`** on branch `paper` with clear messages. Then decide
   whether to bump `\PaperCommit` (self-referential — current `71c5c5c`
   correctly points at the artifact commit; keep it).
7. **Fix `paper/Makefile`**: `TECTONIC ?= ../.cache/tectonic/tectonic.exe`
   → actual path is `../.cache/tectonic/tectonic.exe` (binary inside
   `.cache/tectonic/` dir). Makefile currently wrong.
8. **Delete or keep** `paper/references.draft.bib` (superseded by
   references.bib).
9. **User must fill**: real author name/affiliation/venue in `main.tex`
   `\author`; possibly shorten title. Then final answer to user per spec:
   chosen title, contribution list + evidence, top-5 numbers + source
   files, downgraded/removed claims, dropped references, unrun
   experiments, and fields user must supply.

## 5. TRAPS / RULES FOR THE NEXT AGENT

- **Never hand-type a number into the paper.** If prose needs a value,
  add a `mac()` line in `make_tables.py` reading a real artifact, use
  `\NumXxx{}` in tex. `audit_claims.py` flags bare literals — review each.
- **TeX macro names cannot contain digits** — `\NumCmpE1Best` broke the
  build once; use Eone/Etwo/Ethree, Pninefive, Fone spellings.
- **`%` must be escaped** in generated table cells (booktabs `\noalign`
  errors); generator wraps area buckets in math mode.
- **Tectonic V1 mode only**: `tectonic --keep-logs main.tex` from inside
  `paper/`. `-X build`/Tectonic.toml needs a split `_preamble.tex` layout —
  don't use it. Tectonic runs BibTeX automatically (writes main.bbl).
- **Don't run any training without asking the user** — the goal spec
  requires approval for extra experiments (orientation ablation,
  leaky-vs-grouped stitch split, resolution ablation were proposed but
  NOT run; do not fabricate them).
- **Test sets are single-eval by design**; seed repeats are validation
  only. Never re-score test.
- Confusion matrix has **zero** Hole↔DropStitch swaps — do not claim the
  ambiguity shows as class confusion; it shows as extra Hole detections
  (6/12 recorded FPs are Hole) and lowest per-class AP.
- Stitch "Normal 0/432" is the honest negative result — keep it prominent.
- Do NOT claim public/serverless deployment — only local serving evidence
  exists (docs/DEPLOYMENT_EVIDENCE.md, 12 uploads, warm ~582 ms, cold
  restart ~3.2 s median).
- Git: work on `paper` branch; don't commit models/datasets/weights
  (gitignored anyway). Commit style: short imperative; the repo's history
  uses plain messages.
