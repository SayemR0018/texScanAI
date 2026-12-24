# TexScan AI paper

[IEEEtran PDF](main.pdf) · [source package](texscan-arxiv.zip) ·
[claim map](CLAIMS_EVIDENCE.md) · [reference checks](REFERENCE_CHECK.md) ·
[evaluation](../docs/EVALUATION_REPORT.md)

Use **`final-review`** with full history and tags. The `results-freeze`
tag identifies the evidence, **not** the paper. The manuscript continues
the existing IEEE conference template. In `main.tex` set `\PaperAuthor`,
`\PaperAffiliation`, `\PaperCourse` and `\PaperVenue` before submission.
The authors must check all claims, update the AI assistance disclosure to
match their work and review the venue's policies. No submission has been made.

## Rebuild on the prepared Windows computer

```powershell
Set-Location -LiteralPath 'D:\Projects\TexScan AI'
& '.\.venv\Scripts\python.exe' -B '.\paper\build.py' --offline
```

The equivalent with local Python and Make is `make paper`
(`make paper ARGS=--offline` with a populated bundle cache). The Python
command does not require Bash, Make, Node, a GPU, the datasets or the model
binaries. It never trains, scores or changes an operating point.

## Prepare a fresh workspace

From the project root with Python 3.12 and Git:

```powershell
. '.\scripts\env.ps1'
if (!(Test-Path -LiteralPath '.\.venv\Scripts\python.exe')) { py -3.12 -m venv '.\.venv' }
& '.\.venv\Scripts\python.exe' -B -m pip install -r '.\paper\requirements.txt'
```

Obtain Tectonic 0.17.0 from the [official releases](https://github.com/tectonic-typesetting/tectonic/releases).
Extract the Windows executable as `.cache\tectonic\tectonic.exe` in the
checkout, not in the user profile or global PATH. On other systems use
`.cache/tectonic/tectonic`. `TECTONIC` may point to another **in-project**
executable. For the initial TeX bundle download, omit `--offline`:

```powershell
& '.\.venv\Scripts\python.exe' -B '.\paper\build.py'
```

Stop if installation or verification fails. Project caches are under
`.cache`, including `tex-home`, `texcache`, `mpl` and `tmp`.
Numerical author identifiers can trigger an audit failure. Review and
document new identifiers in `tools/audit_claims.py`; never whitelist a
measurement.

## Build contract

1. `scripts.check_numbers --pre-freeze` checks the tag, release files,
   reports, scores and public copies before regenerating anything.
2. `tables/make_tables.py`, `figures/make_figures.py` and
   `tools/audit_claims.py` regenerate the TeX tables, macros, figure
   PDFs and claim map. Edit section sources, not rendered cells.
3. `build.py` stages the source in a clean directory, compiles with
   Tectonic and BibTeX and checks the final logs, fonts, bibliography and
   pagination. The previous PDF and bibliography are not inputs.
4. It packages `main.tex`, `main.bbl`, `references.bib`, sections, tables
   and figure PDFs. It rebuilds the ZIP in another clean directory offline
   and compares page-separated text. Only then are the PDF, BBL, logs and
   ZIP published. The ZIP is for typesetting, not recomputing the study.

For a read-only consistency check, run
`& '.\.venv\Scripts\python.exe' -B -m scripts.check_numbers`.
Render review sheets with
`& '.\.venv\Scripts\python.exe' -B '.\paper\tools\preview.py'`.
See [QA](QA_REPORT.md) for the tested toolchain and residual issues.
arXiv processing itself has not been tested. Check distribution rights
for the CC BY-NC example images before choosing a submission licence.
