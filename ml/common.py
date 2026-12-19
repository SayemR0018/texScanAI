import hashlib
import json
import subprocess
from datetime import UTC, datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
RESULTS = DOCS / "results"
MODELS = ROOT / "deploy/models"
DATA = ROOT / "ml/datasets"
FABRIC = DATA / "bdfd9"
STITCH = DATA / "stitchingnet"
RUNS = ROOT / "ml/runs"
CHECKPOINTS = ROOT / "ml/checkpoints"


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def save(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    tmp.replace(path)


def provenance(command):
    return {
        "command": command,
        "commit": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], text=True, cwd=ROOT
        ).strip(),
        "utc": datetime.now(UTC).isoformat(),
    }


def register(run, files):
    index = RESULTS / "results_manifest.json"
    entries = read(index) if index.exists() else {}
    for path in files:
        entries[path.relative_to(ROOT).as_posix()] = {**run, "sha256": sha(path)}
    save(index, entries)


def log(run, message):
    with (DOCS / "EXPERIMENT_LOG.md").open("a", encoding="utf-8") as f:
        f.write(
            f"\n## {run['utc']}\n\n`{run['command']}` at `{run['commit']}`\n\n{message}\n"
        )
