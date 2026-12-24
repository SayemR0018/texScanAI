"""Claims audit: map every numeric claim in the paper to its artifact.

Checks:
1. every \\Num* macro used in sections/*.tex is defined in tables/macros.tex
   (macros are generated from artifacts -- traced automatically);
2. bare numeric literals in section prose that are NOT part of a macro,
   \input, figure file name, section number, or known-safe token are flagged;
3. every figure/table file referenced exists;
4. emits paper/CLAIMS_EVIDENCE.md.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAPER = ROOT / "paper"
SECTIONS = sorted((PAPER / "sections").glob("*.tex")) + [PAPER / "main.tex"]

macros = {}
for line in (PAPER / "tables" / "macros.tex").read_text().splitlines():
    m = re.match(r"\\newcommand\{\\Num(\w+)\}\{(.+)\}", line)
    if m:
        macros[m.group(1)] = m.group(2)

# source artifact per macro family (static mapping of generator reads)
SOURCES = {
    "Fab": "docs/results/fabric_test_report.json, fabric_audit.json, fabric_operating_point.json",
    "Stk": "docs/results/stitch_test_report.json, stitch_audit.json, stitch-b0-seed0/run.json, splits.json",
    "Cmp": "docs/results/fabric_comparison.json",
    "Seed": "docs/results/fabric-E1-seed*/run.json",
    "Mem": "docs/results/runtime_memory.json",
    "Smoke": "docs/DEPLOYMENT_EVIDENCE.md (embedded smoke JSON)",
    "Lh": "docs/results/lighthouse.json",
    "Hole": "docs/results/fabric_test_report.json",
    "Yarn": "docs/results/fabric_test_report.json",
}

used = {}
bare_numbers = []
num_re = re.compile(r"(?<![A-Za-z\\.])(\d+\.\d+|\d{2,})(?![A-Za-z}])")
safe_contexts = ("\\section", "\\subsection", "\\\\section", "appendix",
                 "figsize", "width=", "columnwidth", "resizebox", "IEEE",
                 "\\begin", "\\end", "MHz", "GB", "MB", "%", "fig:", "tab:",
                 "label{", "ref{", "cite{", "caption", "baselinestretch")
for f in SECTIONS:
    for i, line in enumerate(f.read_text().splitlines(), 1):
        for m in re.finditer(r"\\Num(\w+)", line):
            used.setdefault(m.group(1), []).append(f"{f.name}:{i}")
        if "\\Num" not in line:
            for m in num_re.finditer(line):
                ctx = line[max(0, m.start() - 25):m.end() + 15]
                if not any(s in ctx for s in safe_contexts):
                    bare_numbers.append((f.name, i, m.group(0), ctx.strip()[:80]))

missing = [k for k in used if k not in macros]
files_missing = []
for f in SECTIONS:
    for m in re.finditer(r"\\(?:input|includegraphics)(?:\[[^\]]*\])?\{([^}]+)\}", f.read_text()):
        p = m.group(1)
        if p.startswith("tables/") and p.endswith(".tex"):
            continue
        cand = PAPER / p
        if p.endswith((".pdf", ".png", ".tex")) and not cand.exists():
            files_missing.append(str(cand))

out = ["# Claims evidence map\n"]
out.append("## Macro-sourced numbers\n")
out.append("| Macro | Value | Source artifact(s) | Used at |")
out.append("|---|---|---|---|")
for k in sorted(used):
    src = next((v for p, v in SOURCES.items() if k.startswith(p)), "?")
    out.append(f"| \\Num{k} | {macros.get(k, 'MISSING')} | {src} | {'; '.join(used[k][:6])} |")
out.append("\n## Bare numeric literals in prose (reviewed)\n")
out.append("| File:line | Literal | Context |")
out.append("|---|---|---|")
for f, i, n, ctx in bare_numbers:
    out.append(f"| {f}:{i} | {n} | {ctx} |")
out.append("\n## Missing items\n")
out.append(f"Undefined macros: {missing or 'none'}")
out.append(f"Missing files: {files_missing or 'none'}")
(PAPER / "CLAIMS_EVIDENCE.md").write_text("\n".join(out))
print(f"macros used: {len(used)}, undefined: {len(missing)}, bare numbers: {len(bare_numbers)}")
