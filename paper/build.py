"""Rebuild the paper and test its source archive without models or training data."""

import argparse
import hashlib
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from paper.tools.tex import CACHE, PAPER, ROOT, compile_tex, environment, sources, stage

ARCHIVE = "texscan-arxiv.zip"


def run(*args):
    subprocess.run(
        [sys.executable, "-B", *args], cwd=ROOT, env=environment(), check=True
    )


def check_log(log, biblog):
    # Tectonic's console includes the first (unresolved) pass. Only the last
    # .log reflects the cross-references in the PDF.
    errors = re.findall(
        r"^.*(?:^! |Overfull \\[hv]box|Missing character:|Warning:|"
        r"undefined (?:references|citations)|Rerun to get|substituted).*$",
        log,
        re.MULTILINE,
    )
    errors.extend(
        re.findall(
            r"^.*(?:Warning--|error message|couldn't open).*$", biblog, re.MULTILINE
        )
    )
    if errors:
        raise ValueError("Final typesetting failed:\n" + "\n".join(errors))
    return log.count(r"Underfull \hbox"), log.count(r"Underfull \vbox")


def inspect(directory, *, packaged=False):
    def text(name):
        return (directory / name).read_text(encoding="utf8")

    biblog = directory / "main.blg"
    if not packaged and not biblog.is_file():
        raise ValueError("Clean source build did not run BibTeX")
    h, v = check_log(text("main.log"), text("main.blg") if biblog.is_file() else "")
    keys = re.findall(r"(?m)^@\w+\{([\w:-]+),", text("references.bib"))
    items = re.findall(r"\\bibitem\{([^}]+)\}", text("main.bbl"))
    if sorted(keys) != sorted(items) or not items:
        raise ValueError("Compiled bibliography differs from the checked source")
    with pymupdf.open(directory / "main.pdf") as doc:
        pages = [p.get_text() for p in doc]
        fonts = {f[0]: f for page in doc for f in page.get_fonts(full=True)}
        for xref, font in fonts.items():
            if font[2] == "Type3" or not xref or not doc.extract_font(xref)[3]:
                raise ValueError(f"Missing or bitmap font: {font[3]}")
        names = {font[3].split("+")[-1] for font in fonts.values()}
    if not fonts or any(not p.strip() or "??" in p or "\ufffd" in p for p in pages):
        raise ValueError("Blank page, missing font, glyph or unresolved reference")
    refs = next(i for i, p in enumerate(pages, 1) if "REFERENCES" in p.splitlines())
    appendix = next(i for i, p in enumerate(pages, 1) if "APPENDIX A" in p.splitlines())
    if not 8 <= refs <= 9 or appendix < refs or len(pages) > 12:
        raise ValueError(f"Review pagination: {len(pages)} pages, references on {refs}")
    print(
        f"{directory.name}: {len(pages)} pages; references p.{refs}, appendix p.{appendix}; "
        f"{len(items)} bibliography entries; {len(names)} embedded font names; "
        f"no warnings or overfull boxes; underfull h/v: {h}/{v}."
    )
    return hashlib.sha256("\f".join(pages).encode()).digest()


def package(work, unpack):
    # Only the reviewed source set and the newly generated bibliography.
    # Record a fixed timestamp and permissions rather than machine metadata.
    names = sorted([p.relative_to(PAPER).as_posix() for p in sources()] + ["main.bbl"])
    with ZipFile(work / ARCHIVE, "w") as z:
        for name in names:
            info = ZipInfo(name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info, (work / name).read_bytes(), compress_type=ZIP_DEFLATED)
    with ZipFile(work / ARCHIVE) as z:
        if z.namelist() != names or z.testzip() is not None:
            raise ValueError("Source archive failed its inventory or CRC check")
        z.extractall(unpack)
    print(f"Checked {len(names)} source entries in {ARCHIVE}.")


def build(offline):
    run("-m", "scripts.check_numbers", "--pre-freeze")
    run("paper/tables/make_tables.py")
    run("paper/figures/make_figures.py")
    run("paper/tools/audit_claims.py")
    with tempfile.TemporaryDirectory(prefix="paper-", dir=CACHE) as tmp:
        work = Path(tmp) / "clean"
        unpack = Path(tmp) / "archive"
        stage(work)
        compile_tex(work, offline=offline)
        expected = inspect(work)
        package(work, unpack)
        compile_tex(unpack, offline=True)
        if inspect(unpack, packaged=True) != expected:
            raise ValueError("Archive rebuild changed the text or pagination")
        for name in ("main.pdf", "main.bbl", "main.log", "main.blg", ARCHIVE):
            shutil.copyfile(work / name, PAPER / name)
    print("Published main.pdf, main.bbl and source ZIP after a clean archive rebuild.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--offline", action="store_true", help="Use only the local TeX bundle cache"
    )
    build(parser.parse_args().offline)
