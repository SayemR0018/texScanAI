"""Reject unattributed numerals, stale generated values, missing exhibits and citation drift."""

import argparse
import hashlib
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from paper.figures.make_figures import SOURCES
from paper.tables.make_tables import freeze, render
from paper.tools.tex import PAPER

MAP = PAPER / "CLAIMS_EVIDENCE.md"
LITERALS = {
    "BDFD9 v3": "fabric_audit.json source.record; nath2026bdfd9",
    "BDFD9": "fabric_audit.json source.record",
    "MobileNetV2": "references.bib sandler2018mobilenetv2",
    "YOLOv10": "references.bib wang2024yolov10",
    "YOLO26": "references.bib ultralytics_yolo26; detector args.yaml model",
    "YOLO26s": "fabric-E1-seed0/args.yaml model",
    "EfficientNet-B0": "ml/training/train_stitch.py build; stitch-b0-seed0/args.json",
    **{
        f"F{i}": "fabric_test_report.json breakdown.factory_id (site identifier)"
        for i in range(1, 5)
    },
    "p95": "95th percentile; runtime_memory.json, fabric_comparison.json, local_http.json and scripts/render_results.py",
    "CC BY 4.0": "DataCite nath2026bdfd9 rightsList",
    "CC BY-NC 4.0": "DataCite jung2025stitchdata rightsList",
    "AGPL-3.0": "LICENSE and THIRD_PARTY_NOTICES.md",
    r"\url{https://github.com/SayemR0018/texScanAI}": "README.md repository; remote origin",
    r"\path{.\scripts\run_local.ps1}": "scripts/run_local.ps1 executable filename",
}
PREAMBLE = {
    r"\RequirePackage[T1]{fontenc}": "typesetting font encoding",
    r"\newcommand{\Fscore}{\ensuremath{F_1}}": "ml/evaluation/detection.py operating_metrics; classification_report f1-score",
    r"\newcommand{\APE}{AP\ensuremath{_{50}}}": "ml/evaluation/detection.py IOUS first",
    r"\newcommand{\APA}{AP\ensuremath{_{50:95}}}": "ml/evaluation/detection.py IOUS endpoints",
    r"\newcommand{\tighttable}{\centering\footnotesize\setlength{\tabcolsep}{.46em}}": "typographic cell separation in em",
}
TOKEN = re.compile(
    r"(?<!\w)(?:"
    + "|".join(map(re.escape, sorted(LITERALS, key=len, reverse=True)))
    + r")(?!\w)"
)
MACRO = re.compile(r"\\Num([A-Za-z]+)")
CITE = re.compile(r"\\cite\{([^{}]+)\}")
FIGURE = re.compile(r"\\includegraphics(?:\[[^\]]*\])?\{figures/(\w+)\.pdf\}")
TABLE = re.compile(r"\\input\{tables/(tab_\w+\.tex)\}")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def tex(path):
    return path.read_text(encoding="utf-8")


def no_comments(text):
    return re.sub(r"(?m)(?<!\\)%.*$", "", text)


def references(body, bib, log):
    keys = re.findall(r"(?m)^@\w+\{([\w:-]+),", bib)
    cited = {key.strip() for group in CITE.findall(body) for key in group.split(",")}
    require(
        30 <= len(keys) <= 45 and len(keys) == len(set(keys)),
        "Bibliography length or duplicate key",
    )
    require(set(keys) == cited, f"Citation mismatch: {sorted(set(keys) ^ cited)}")
    require(sha(bib.encode()) in log, "Unreviewed change to references.bib")
    for key in keys:
        records = re.findall(r"(?ms)^## " + re.escape(key) + r"\n(.*?)(?=^## |\Z)", log)
        require(
            len(records) == 1
            and "[metadata](https://" in records[0]
            and len(records[0].split("\n\n")) >= 4,
            "Missing reference check: " + key,
        )
    return keys


def check_literals(line, where, entries):
    if line in PREAMBLE and where.startswith("main.tex:"):
        entries[line].append(where)
        return

    def record(match):
        entries[match[0]].append(where)
        return " "

    # Exclude only resolved keys and file names, not a line that happens to
    # contain a citation, macro, caption or figure. Widths are checked too.
    line = CITE.sub(" ", line)
    line = re.sub(r"\{figures/fig\d+_\w+\.pdf\}", " ", line)
    line = TOKEN.sub(record, line)
    require(not re.search(r"\d", line), f"Unmapped literal at {where}: {line.strip()}")


def exhibits(body, expected_tables):
    labels = re.findall(r"\\label\{([^}]+)\}", body)
    uses = set(re.findall(r"\\ref\{([^}]+)\}", body))
    require(len(labels) == len(set(labels)), "Duplicate labels")
    require(not uses - set(labels), f"Undefined references: {uses - set(labels)}")
    for kind, pattern, expected, prefix in [
        ("figure", FIGURE, set(SOURCES), "fig:"),
        ("table", TABLE, set(expected_tables), "tab:"),
    ]:
        blocks = re.findall(
            r"\\begin\{" + kind + r"\*?\}(.*?)\\end\{" + kind + r"\*?\}",
            body,
            re.DOTALL,
        )
        found = pattern.findall(body)
        require(
            len(found) == len(expected) == len(blocks) and set(found) == expected,
            f"Missing or duplicate {kind}: {set(found) ^ expected}",
        )
        for block in blocks:
            labels = re.findall(r"\\label\{(" + prefix + r"\w+)\}", block)
            require(
                len(pattern.findall(block)) == len(labels) == 1
                and labels[0] in uses
                and r"\caption{" in block,
                f"Unreferenced or uncaptained {kind}: {labels}",
            )
    require(body.count(r"\includegraphics") == len(SOURCES), "Unregistered graphic")


def abstract_words(source):
    abstract = source.split(r"\begin{abstract}")[1].split(r"\end{abstract}")[0]
    # Each macro or compound counts as one word, as in the editable source.
    return len(abstract.split())


def verify_generated(outputs, folder):
    require(
        {p.name for p in folder.glob("*.tex")} == set(outputs),
        "Unregistered or missing generated table",
    )
    for name, expected in outputs.items():
        require(tex(folder / name) == expected, "Stale generated values: " + name)


def report():
    pub = render()
    verify_generated(pub.outputs(), PAPER / "tables")
    require(
        {p.stem for p in (PAPER / "figures").glob("*.pdf")} == set(SOURCES),
        "Figure inventory mismatch",
    )
    files = [PAPER / "main.tex", *sorted((PAPER / "sections").glob("*.tex"))]
    texts = {p.name: no_comments(tex(p)) for p in files}
    includes = re.findall(r"\\input\{sections/(\w+)\}", texts["main.tex"])
    require(
        sorted(includes) == sorted(p.stem for p in files[1:]),
        "Missing or duplicate section",
    )
    body = "\n".join(texts.values())
    keys = references(
        body, tex(PAPER / "references.bib"), tex(PAPER / "REFERENCE_CHECK.md")
    )
    exhibits(body, pub.tables)
    count = abstract_words(body)
    require(150 <= count <= 220, f"Abstract word count: {count}")
    used = defaultdict(list)
    fixed = defaultdict(list)
    for filename, text in texts.items():
        for i, line in enumerate(text.splitlines(), 1):
            where = f"{filename}:{i}"
            for name in MACRO.findall(line):
                require(name in pub.numbers, f"Undefined macro: {name}")
                used[name].append(where)
            check_literals(line, where, fixed)
    missing = set(pub.numbers) - set(used)
    require(not missing, f"Unused macros: {sorted(missing)}")
    out = [
        "# Claims and evidence",
        "",
        f"Generated by `paper/tools/audit_claims.py` from `results-freeze` (`{freeze()}`).",
        (
            "Data paths below are relative to `docs/results/` unless a repository path is shown. "
            "Estimates are rounded only in the renderer. Full-precision operating points remain in the reports. "
            "Brackets in results are marginal percentile intervals, not comparisons of runs. "
            "Line references refer to the TeX sources. Citation identifiers resolve through `REFERENCE_CHECK.md`."
        ),
        "",
        (
            f"Abstract: {count} source words. {len(keys)} cited and checked entries. "
            f"{len(pub.numbers)} sourced macros, {len(pub.rows)} table rows, {len(SOURCES)} referenced figures. "
            "No unmapped numeric literals."
        ),
        "",
        "## Prose and captions",
        "",
        "| Macro | Printed value | Field or calculation | Uses |",
        "|---|---|---|---|",
    ]
    for k, (v, source) in sorted(pub.numbers.items()):
        out.append(f"| `\\Num{k}` | `{v}` | {source} | {', '.join(used[k])} |")
    out.extend(
        [
            "",
            "## Identifiers, notation and typesetting",
            "",
            "| Token | Basis | Uses |",
            "|---|---|---|",
        ]
    )
    for token, places in sorted(fixed.items()):
        out.append(
            f"| `{token}` | {LITERALS.get(token) or PREAMBLE[token]} | {', '.join(places)} |"
        )
    out.extend(
        [
            "",
            "## Generated table cells",
            "",
            (
                "The header notation follows the definitions above. In particular p95 is a percentile, not a confidence level. "
                "Each data line below is checked byte for byte against a fresh render, including column order and interval endpoints."
            ),
            "",
            "| Input line | Cells in order | Source |",
            "|---|---|---|",
        ]
    )
    for line, (value, source) in pub.rows.items():
        out.append(f"| `{line}` | `{value}` | {source} |")
    out.extend(
        ["", "## Graphics", "", "| PDF | Inputs | File SHA-256 |", "|---|---|---|"]
    )
    for key, source in SOURCES.items():
        out.append(
            f"| {key}.pdf | {source} | `{sha((PAPER / 'figures' / (key + '.pdf')).read_bytes())}` |"
        )
    out.extend(
        [
            "",
            "## Source context",
            "",
            (
                "This fingerprint binds the locations above to their text, including adjacent labels. "
                "It detects stale copy; it cannot independently establish the meaning of a sentence."
            ),
            "",
            f"`{sha(body.encode())}`",
            "",
        ]
    )
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    text = report()
    if args.check:
        require(
            tex(MAP) == text,
            "Claims map is out of date; review the changes and rebuild the paper",
        )
    else:
        MAP.write_text(text, encoding="utf-8", newline="\n")
    print(next(line for line in text.splitlines() if line.startswith("Abstract:")))


if __name__ == "__main__":
    main()
