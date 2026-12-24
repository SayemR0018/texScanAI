# Paper build

**Inherited draft only, not a submission.** The previous PDF, claims,
references and build notes below are under review. Use `STATUS.md` and
`../docs/EVALUATION_REPORT.md` for the current verified evidence.

Contents: `main.tex` (IEEEtran), `sections/*.tex`, `references.bib`
(verified — see REFERENCE_CHECK.md), `tables/make_tables.py`,
`figures/make_figures.py`, `tools/audit_claims.py`.

## Rebuild everything (from repo root)

```bash
python paper/tables/make_tables.py    # artifacts -> tables + number macros
python paper/figures/make_figures.py  # artifacts -> vector PDF figures
cd paper && ../.cache/tectonic/tectonic.exe --keep-logs main.tex
python tools/audit_claims.py          # regenerate CLAIMS_EVIDENCE.md
```

or `make -C paper paper` (Tectonic path via `TECTONIC=` override).

Requirements: repo `.venv` (numpy, matplotlib, Pillow, psutil) and a
Tectonic binary (v0.17 tested). No model weights or datasets are needed:
all numbers and qualitative panels come from committed JSON/CSV artifacts
under `docs/results/` plus committed sample images.

Notes: `\PaperCommit` in main.tex records the artifact commit the paper
describes. `\NumSeedTwo*` macros appear only when the seed-2 replay
artifact exists, so seed-2 prose is conditional.
