# TexScan AI — final-review handoff

**Current state: local review, paper and demo complete.** Start with
[the runbook](../docs/DEMO_RUNBOOK.md), [PDF](main.pdf), [QA](QA_REPORT.md),
[findings](../docs/FLAW_LOG.md) and [owner actions](../docs/BLOCKERS.md).
No public app is confirmed. The phase notes below are chronological, not
instructions to repeat completed measurements. See Phase 7 for safe commands.

Work on `final-review`, rooted at the local paper checkpoint `04edc77`.
Read [the intake audit](HANDOVER_AUDIT.md). The previous handoff remains
available verbatim via `git show 04edc77:paper/STATUS.md`; its claims are
not current release evidence. All commands below are PowerShell from
`D:\Projects\TexScan AI`. Keep all caches and temporary clones here.

## Phase 1 — orientation (2026-12-24)

- Done: inventoried Git, runtime, ignored data, checkpoints and paper;
  indexed the original claims. Existing paper/PDF is a draft, not a release.
- Verified: full Git blob pass and `scripts.verify_results --committed`
  matched 57 entries from 15 revisions. No test metric has been revalidated
  yet. Seed two lacks completion evidence. Do not resume training.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.verify_results --committed`
  then check source archives, split integrity, frozen checkpoint digests,
  threshold provenance and independent final-only replay.
- Blockers: permission required for long local jobs, retraining or selection
  changes. No verified public app. No tag yet; paper completion follows the
  results freeze. P3 requires explicit approval.

## Phase 2a — input and selection audit (2026-12-24)

- Approval received for local full verification, replay and fresh-install/browser
  checks only. No training, new model decisions, paid compute or P3.
- Passed `python -B -m scripts.verify_inputs --only data` and `--only training`:
  archive contents, decoded pixels, labels, groups, split reports, all six
  completed histories, checkpoint and staged export hashes agree. Detector
  choice and threshold committed before testing. Stitch pre-test order is
  consistent in code and local timestamps, not independently committed.
  Seed one stopped before its successful restart; seed two stops at epoch 77.
- `scripts.replay_results.validation()` reproduced the two decisions from
  validation. Release-audit and detector-metric tests: 13 passed. Original
  backend suite also exited successfully. New replay, strict-parity diagnostic
  and isolated memory collection still need release runs.
- Next: `& '.\.venv\Scripts\python.exe' -B -u -m scripts.replay_results --predict --id final-review`
  once, then `& '.\.venv\Scripts\python.exe' -B -u -m scripts.replay_results --score --record --id final-review`.
  Do not run two manifest writers at once. No tag or public release yet.

## Phase 2b — independent reporting (2026-12-24)

- `0b2bbd3`: **completed** fresh ONNX reporting pass and the exact two
  commands above. Do not run `--predict` again. COCOeval and independent
  matching agreed; NumPy and sklearn agreed; all original image bootstrap
  intervals reproduced. `scripts.parity --record` reproduces one strict
  numerical failure, no decision differences. `scripts.measure_memory
  --record` supersedes the old peak claims. Verified 59 manifest entries.
- Read [evaluation](../docs/EVALUATION_REPORT.md) and the [flaw log](../docs/FLAW_LOG.md).
  The historical stitch decision time, classifier failure and incomplete
  seed runs are disclosed. No test-based change authorized or needed.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.verify_results --committed`.
  The README `make setup` experiment uses the ignored `.cache/fc` clone.
  Continue the live API, browser and Windows review, then numeric and
  freeze gates. Deployment credentials not available for backend.

## Phase 3a — application baseline and local recovery

- Fresh clone `.cache/fc` at `0b2bbd3`: committed manifest passes.
  Stopped legacy `make setup` after 1,169 s still downloading CUDA.
  Runtime-only install with `uv pip install --offline --python
  '.\.cache\fc\.venv\Scripts\python.exe' -r '.\.cache\fc\requirements.txt'`
  and `pip check` passed. Source-only Uvicorn exits 3, missing `fabric.onnx`
  as expected. No new data downloaded or training attempted.
- Baseline `npm ci`, guard, lint, TypeScript, Vitest, build and live HTTP
  predictions passed. New API checks: 20 passed; future scoring and release
  safeguards: 4 passed. PowerShell `scripts\run_local.ps1 -Check` built,
  started, called both releases and stopped. No Docker, no Modal sign-in
  or supplied public origins, no matching linked Vercel Git project.
- Added test-only sample curation with source byte checks; `--prepare`
  verified nine photos and eleven crops covering all reference classes.
  Next `& '.\.venv\Scripts\python.exe' -B -m scripts.qualitative_predictions --record`
  after committing the generator. Then finish the UI and browser evidence,
  run the clean-clone launch with supplied graphs, numeric and freeze gates.

## Phase 3b — application checks and curated evidence

- `2627fe7`: full `python -B -m pytest -qs backend/tests --cov=backend.app
  --cov=ml.inference --cov-report=term-missing` → 40 passed, 90% aggregate.
  Sample evidence and UI index generated; 80 manifest entries verified.
  TypeScript now checks tests too. The production-browser run passed all
  three baseline flows with real HTTP, PNG/JSON, reload and four widths.
  Inspected captures; corrected chart animation at capture, score rounding
  near endpoints and mobile access to findings. Added a delayed-response
  regression using real endpoints. Noninteractive Git push dry run passed.
- Next: `powershell.exe -NoProfile -ExecutionPolicy Bypass -File '.\scripts\run_local.ps1' -Test -Record`
  once from the committed UI. Verify `local_http.json` and screenshots, then
  test the final clone, refresh all claims, block drift and gate freeze.

## Phase 3c — verification complete for local application

- At `f3f9b57`, the recording command above passed: Vitest 2, Playwright
  4, all 20 live HTTP comparisons, CORS and upload rejections. Raw timings
  in `docs/results/local_http.json`. Screenshots were inspected. Second
  in-project `.cache/clean` clone passed offline `-Check` with only runtime
  packages and supplied exports, no training tree. No public service
  verified. See `docs/DEPLOYMENT_EVIDENCE.md`, `docs/BLOCKERS.md`.
- Rebuilt public metrics with `scripts.render_results`; app, cards and
  viva now disclose failure cases and scope. The paper remains draft.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.verify_results --committed`.
  Finish `scripts/check_numbers.py`, test drift rejection and freeze the
  local inputs, then begin paper generation and citation review.

## Phase 4 — local results freeze

- `scripts.check_numbers --pre-freeze` passed (81 manifest entries,
  18 generating revisions). Report copies agree byte for byte. Ruff and
  `pip check` pass. Backend, parity, safeguards and deliberate numerical
  corruption checks passed together: 48 tests. `a57c2a9` pushed.
- Freeze this evidence revision only as `results-freeze`. It does not
  certify the inherited paper, a public deployment, classifier readiness
  or the historical stitch timestamp. Strict stitch parity still fails
  one sample. Do not refit, reselect or record new measurements.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.verify_results --committed`
  then verify the tag, run the release scan and push. Continue the existing
  manuscript with audited source generation, references and local TeX QA.

## Phase 5a — literature and build prerequisites

- Annotated `results-freeze` pushed at `a99d66f` on `final-review` after
  the tagged number gate and redacted scan (411 blobs, 50 commits, one tag).
  Do not move it. Only reporting and demo work follow.
- Reconciled 35 bibliographic records including article bylines, years,
  venues, dataset rights and paper vs preprint differences. Reading links,
  scope and limitations: `REFERENCE_CHECK.md`. Original unverified
  bibliography and obsolete sidecars remain in `04edc77`. Tectonic 0.17.0
  built a minimal IEEEtran page with `paper/tools/tex.py`'s isolated home
  under `.cache`. PyMuPDF 1.28.2 is in the project venv.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.check_numbers --pre-freeze`
  then complete the existing section files and generators. The inherited
  PDF is still quarantined and the revised bibliography is not reconciled
  with the draft until the full paper gate runs. Do not submit it.

## Phase 5b — generated publication inputs

- `c53282f`: primary reading log and bibliography checks passed. The local
  engine fetched the IEEEtran and document packages into `.cache/texcache`.
- `python -B paper/tables/make_tables.py` generated ten tables, 84 traced
  rows and 125 source macros. `python -B paper/figures/make_figures.py`
  produced eleven PDFs, with real captures, reviewed boxes, uncertainty,
  operating curves and measured costs. Reviewed the two preview sheets.
  PyYAML pin corrected to the installed 6.0.5. Freeze unchanged.
- Next: `& '.\.venv\Scripts\python.exe' -B 'paper\tools\preview.py' --figures`
  to inspect regenerated panels. Complete section reconciliation, the
  replacement claims guard, TeX build, PDF QA and archive before release.

## Phase 5c — compiled manuscript and archive

- `99b18cb` supplies the generators. Reconciled all sections and captions,
  retained IEEEtran, produced `main.pdf`, `main.bbl`, `CLAIMS_EVIDENCE.md`
  and `texscan-arxiv.zip`. The tag check now fails on a missing or moved
  tag, modified manifest, screenshots or other frozen inputs.
- `python -B paper/build.py --offline` and `make paper ARGS=--offline`
  both rebuilt from reports and recompiled the isolated 41-file ZIP.
  Matching page text, 12 pages, references on 9, appendices from 10;
  35 entries, 18 embedded font names, no unresolved references or overfull
  boxes. Read every rendered page. Publication and number tests: 25 passed.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.check_numbers`.
  Replace the obsolete internal paper audit, novelty and simulated-review
  notes; log PDF QA. Then finish the demo runbook, remove unsupported
  acquisition-device claims and check the real offline UI again. No new
  test selection, hosting or optional presentation materials approved.

## Phase 5d — review and publication QA

- `2d5e45b` contains the rebuilt manuscript, PDF and source package.
  `scripts.check_numbers` passed in full. R09, R18 and R19 have fix
  revisions in `docs/FLAW_LOG.md`. `AUDIT.md`, `NOVELTY.md`,
  `REVIEW_SIMULATION.md` and `QA_REPORT.md` describe what is supported,
  the review responses, reading limits, final logs and visual checks.
- Remaining submission work: replace all four identity fields, review
  image rights, AI disclosure and venue requirements; then rebuild. No
  public submission or inference deployment has been made here.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.check_release`
  before pushing `final-review`. Complete `docs/DEMO_RUNBOOK.md` and run
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File '.\scripts\run_local.ps1' -Test`
  from the original prepared root. Do not use `-Record`.

## Phase 6 — live faculty rehearsal

- Pushed the paper through `a293973` after a clean history and ZIP scan.
  No public deployment. `docs/DEMO_RUNBOOK.md` has the six-minute flow,
  warm-up, sample IDs, projector fallback and privacy checklist. There are
  40 viva questions. Removed unsupported equipment claims from the About
  page and publications. Only confirmed team/course fields should be set
  in `frontend/src/project.ts`; blank values stay hidden.
- `scripts.qualitative_predictions` in read-only mode checked every byte
  against the held-out files: nine surface photos and eleven stitch crops,
  all classes. `-Test` from a fresh noninteractive shell passed TypeScript,
  production build, live route probes, Vitest (2) and Chromium (5). The
  new rehearsal allowed only loopback browser requests. The phone and
  projector About captures were inspected. Core foreground/background
  token minimum contrast: dark 7.59:1, light 6.07:1. Lint and formatting
  passed. The demo, safeguard, number and paper test subset passed 33
  tests. No frozen measurement or screenshot was replaced.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.check_numbers`
  then commit the demo, finish the flaw register and perform the final
  release scan and Git push on `final-review`. Keep `results-freeze` fixed.

## Phase 7 — final handoff

- Demo commit `07161bb`. All required local deliverables are tracked.
  `python -B -m pytest -q backend/tests paper/tests` passed **69 tests**
  in 76.49 s, including real checkpoint/export comparisons. The separate
  strict stitch diagnostic remains a disclosed failure, not a passing
  equivalence claim. Full `scripts.check_numbers`, committed manifest,
  Ruff, `pip check`, browser tests and post-freeze whitespace checks passed.
  The freeze remains at `a99d66fdccbce965692ff75d635c99a1b8a7442f`.
- Next demonstration command from `D:\Projects\TexScan AI`:
  `powershell.exe -NoProfile -ExecutionPolicy Bypass -File '.\scripts\run_local.ps1'`
  then open `http://127.0.0.1:5173` after `Ready`. Add `-Check` only
  for a separate preflight that exits. Use the prepared machine or supply
  the exact ignored exports privately. Do not use any recording flags.
- Next paper command: `& '.\.venv\Scripts\python.exe' -B '.\paper\build.py' --offline`.
  Current PDF is the checked 12-page study with identity placeholders.
  No further numerical change is authorized. Before any push run
  `& '.\.venv\Scripts\python.exe' -B -m scripts.check_release` and verify
  remote `final-review` and `results-freeze` references. Do not push `main`.
- Owner: add attribution and course information, review the manuscript
  and image licences, keep a backup of both graphs and approve hosting
  credentials and budget only if a public demonstration is needed.
  Historical timing gaps, incomplete seed histories and poor stitch
  transfer cannot be fixed by editing. No training, new selection, new
  dataset, commercial clearance, public serving or optional P3 work is
  part of this handoff.
