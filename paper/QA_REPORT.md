# Manuscript QA — local release

Build revision `2d5e45b`, evidence tag `results-freeze` at
`a99d66fdccbce965692ff75d635c99a1b8a7442f`. Windows, Python 3.12.3,
local Tectonic 0.17.0, IEEEtran conference format, IEEEtran BibTeX
style, T1 text encoding, [pinned rendering packages](requirements.txt).
The checked PDF is [main.pdf](main.pdf). This is not evidence of a
successful arXiv upload, peer review or compliance with a specific venue.

## Claims, consistency and reading

- **PASS — numerical audit.** `python -B -m scripts.check_numbers` checked
  81 registered artifacts across 18 generating commits, the frozen tag
  and inputs, validation histories, independent scores, both API copies,
  displayed results and the [claim map](CLAIMS_EVIDENCE.md).
  `python -B paper/tools/audit_claims.py --check` re-renders every table
  and macro in memory and checks citation, graphic and source context.
  Output: 179 abstract source words, 35 checked entries, 125 sourced
  macros, 84 table rows and 11 referenced figures. No unmapped numeric
  literals. The source word count treats a compound or macro as one word.
- **PASS — cross-section review.** Compared abstract, protocol, results,
  analysis, limitations and conclusion against the reports. Shared
  values use the same generated definitions. Checked site class support,
  area-bin denominators, pooled versus per-class averaging, validation
  versus test metrics, binary versus uncertainty cutoffs and the separate
  timing populations. Dataset, device and class statements were reviewed
  manually; a lexical guard cannot establish the meaning of prose.
- **PASS — bibliography.** All 35 keys have a [reading record](REFERENCE_CHECK.md),
  a citation and a compiled bibliography entry. No uncited entries, unknown
  keys or duplicate labels. The reviewed BibTeX digest is pinned in the
  log. The source checks used registry abstracts, dataset descriptions,
  software documentation and selected full-text passages; they do not
  establish that every full text was available. Omitted the unresolved
  Tekstilec record, unrelated variants and redundant studies. RF-DETR
  was not a candidate. Corrected the StitchingNet paper versus dataset
  bylines, review authors, article metadata and edition mismatches.
- **Editorial review.** Reread the related work, claims and captions
  against the reading notes for close paraphrase and attribution. The
  discussion uses this study's questions, not the source papers'
  phrasing or scores. Retained technical names, exact bibliography titles,
  class names and interface labels. No obvious copied passages identified;
  this was not an external similarity-database check. See the
  [simulated reviews and responses](REVIEW_SIMULATION.md).

## Rebuild and typesetting

From the repository root in PowerShell:

```powershell
. '.\scripts\env.ps1'
& '.\.venv\Scripts\python.exe' -B -m pytest -q 'paper/tests' 'backend/tests/test_numbers.py' --basetemp='.cache/tmp/pytest-publication'
& '.\.venv\Scripts\python.exe' -B '.\paper\build.py' --offline
& 'make.exe' paper 'ARGS=--offline'
& '.\.venv\Scripts\python.exe' -B '.\paper\tools\preview.py'
```

- **PASS — negative controls.** The publication and number subset passed
  25 tests. It rejects a changed confusion count, published value,
  unregistered number beside a valid macro, caption or citation, edited
  interval, missing graphic, unresolved or uncited entry, unreviewed
  bibliography, missing or moved tag, input drift and defective final logs.
- **PASS — regeneration.** Both build entry points reran the preflight,
  generated 10 tables and 11 figure PDFs, created the claim map, staged
  without an old BBL or PDF and compiled successfully. The plots, diagrams,
  labels and overlays are vector; photographs and actual app screenshots
  are raster inputs. The release includes their attribution and transformations.
- **PASS — final pass.** Both the clean and archive runs reported 12
  pages. The main text ends partway through the first column of page 9;
  references start there, appendices on page 10. This meets the approximate
  eight-body-page target, not a strict eight-page total cap. No unresolved
  references or citations, BibTeX warnings, missing characters, font
  substitutions or overfull boxes. The final log has 6 underfull horizontal
  and 3 underfull vertical boxes. These are spacing diagnostics, not
  overflows. PyMuPDF found embedded programs for all 37 font resources
  (18 distinct names after stripping subset prefixes); no Type 3 fonts.
- **PASS — visual review.** Inspected all page pairs rendered from the
  built PDF. Earlier proofs exposed font substitutions, overflowing replay
  commands and a crowded appendix. Corrected the text encoding, command
  widths and float placement. Rechecked the column edges, matrix legends,
  table headers, plot markers, example overlays and appendix commands.
  Use the [original screenshots](../docs/screenshots) for a projector.
- **PASS — source archive.** [texscan-arxiv.zip](texscan-arxiv.zip)
  contains 41 files: root `main.tex`, `main.bbl`, `references.bib`,
  16 section sources, 11 table/macro sources and 11 figure PDFs. ZIP
  inventory and CRC passed. The bundle recompiled offline in a second
  empty directory with identical extracted text and page boundaries.
  The comparison is not a claim of byte-identical PDF serialization.

## Remaining release conditions

The author, affiliation, course and venue are intentionally placeholders.
Replace them and repeat the checks before submission. Confirm the host's
TeX engine, paper length, AI disclosure policy and rights for non-commercial
StitchingNet imagery. The [study limitations](NOVELTY.md) and
[unavailable public service](../docs/BLOCKERS.md) are not resolved by a
successful paper build. Do not move the tag or refit against these tests.
