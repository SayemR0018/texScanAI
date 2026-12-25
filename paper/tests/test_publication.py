"""Negative controls for the number map, citation and final TeX gates."""

from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest

from paper.build import check_log
from paper.tables.make_tables import render
from paper.tools import audit_claims as audit
from paper.tools.tex import CACHE, PAPER


@pytest.mark.parametrize(
    "line",
    [
        r"At \NumFabThresh{} precision was 0.999.",
        r"\caption{BDFD9 v3, 999 images.}",
        r"A score of 83\%~\cite{redmon2016yolo}.",
        r"\includegraphics[width=0.333\textwidth]{figures/fig7_perclass_ap.pdf}",
    ],
)
def test_bare_number_alongside_a_recognized_token(line):
    with pytest.raises(ValueError, match="Unmapped literal"):
        audit.check_literals(line, "results.tex:10", defaultdict(list))


def test_edit_to_a_generated_interval():
    outputs = render().outputs()
    name = "tab_detector_main.tex"
    CACHE.mkdir(exist_ok=True)
    with TemporaryDirectory(dir=CACHE) as folder:
        path = Path(folder) / name
        text = outputs[name]
        assert "[" in text
        path.write_text(text.replace("[", "[0.999, ", 1), encoding="utf8")
        with pytest.raises(ValueError, match="Stale generated values"):
            audit.verify_generated({name: text}, path.parent)


@pytest.fixture(scope="module")
def body():
    return "\n".join(
        audit.no_comments(audit.tex(p)) for p in (PAPER / "sections").glob("*.tex")
    )


@pytest.mark.parametrize("change", ["unknown", "uncited", "unreviewed"])
def test_citation_mismatch_or_unreviewed_revision(body, change):
    bib = audit.tex(PAPER / "references.bib")
    log = audit.tex(PAPER / "REFERENCE_CHECK.md")
    audit.references(body, bib, log)
    if change == "unknown":
        body += r"\cite{missing2026}"
    elif change == "uncited":
        body = body.replace(r"\cite{redmon2016yolo}", "")
    else:
        bib += "\n% Modified without review"
    with pytest.raises(ValueError, match="Citation mismatch|Unreviewed"):
        audit.references(body, bib, log)


def test_missing_graphic(body):
    tables = render().tables
    audit.exhibits(body, tables)
    incomplete = audit.FIGURE.sub("", body, count=1)
    with pytest.raises(ValueError, match="Missing or duplicate figure"):
        audit.exhibits(incomplete, tables)


@pytest.mark.parametrize(
    ("log", "blg"),
    [
        (r"Overfull \hbox (1pt too wide)", ""),
        (r"Overfull \vbox (14pt too high)", ""),
        ("LaTeX Warning: There were undefined references.", ""),
        ("Missing character: There is no x in font nullfont!", ""),
        ("", "Warning--I didn't find a database entry for missing"),
    ],
)
def test_bad_final_pass_must_not_be_published(log, blg):
    assert check_log(r"Underfull \hbox", "") == (1, 0)
    with pytest.raises(ValueError, match="Final typesetting failed"):
        check_log(log, blg)
