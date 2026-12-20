"""Append local console evidence collected for the tested revision."""

import argparse
import subprocess

from ml.common import DOCS, ROOT, read


def record(revision):
    cache = ROOT / ".cache"
    revision = subprocess.check_output(
        ["git", "rev-parse", "--verify", f"{revision}^{{commit}}"], text=True
    ).strip()
    report = read(cache / "lighthouse-local.json")
    sections = [
        f"\n## Local release checks / {revision}",
        "",
        "Commands from the project environment:",
    ]
    for command, name in [
        (
            "python -m pytest -qs backend/tests --cov=backend.app --cov=ml.inference --cov-report=term-missing",
            "full-tests.log",
        ),
        ("npm --prefix frontend run e2e", "two-model-test.log"),
    ]:
        output = (cache / name).read_text(encoding="utf-8").strip()
        if "passed" not in output or "failed" in output:
            raise ValueError(name)
        sections.extend(["", f"`{command}`", "", "```text", output, "```"])
    sections.extend(
        [
            "",
            (
                "Parity note: an earlier relative/absolute allclose diagnostic failed on "
                "`K_00_036.jpg`. The project acceptance check requires identical top label, binary "
                "and uncertainty decisions plus absolute probability error below 0.02 for every "
                "class. This is not bitwise equivalence. The frozen model and threshold did not change."
            ),
            "",
            (
                f"Local Lighthouse {report['lighthouseVersion']}, {report['fetchTime']}, "
                f"`{report['requestedUrl']}` (Vite development server, not public performance)."
            ),
            "",
            (
                "`frontend/node_modules/.bin/lighthouse http://127.0.0.1:5173/inspect "
                "--only-categories=accessibility,performance,best-practices,seo --quiet "
                "--chrome-flags='--headless --disable-gpu' --output=json --output-path=.cache/lighthouse-local.json`"
            ),
            "",
        ]
    )
    sections.extend(
        f"- {k}: {v['score'] * 100:.0f}/100" for k, v in report["categories"].items()
    )
    with (DOCS / "DEPLOYMENT_EVIDENCE.md").open("a", encoding="utf-8") as f:
        f.write("\n".join(sections) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("revision")
    record(parser.parse_args().revision)
