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


def require_pretest_commit(*paths):
    """A future study must put its decisions in Git before scoring test data."""
    for path in (*paths, DOCS / "EXPERIMENT_LOG.md"):
        name = path.relative_to(ROOT).as_posix()
        blob = subprocess.run(
            ["git", "show", f"HEAD:{name}"], cwd=ROOT, capture_output=True, check=False
        )
        if blob.returncode or blob.stdout.replace(
            b"\r\n", b"\n"
        ) != path.read_bytes().replace(b"\r\n", b"\n"):
            raise RuntimeError(
                f"Commit the validation decision and experiment log before test: {name}"
            )


def register(run, files):
    index = RESULTS / "results_manifest.json"
    entries = read(index) if index.exists() else {}
    for path in files:
        # Hash the same LF bytes a fresh checkout gets on every platform.
        if path.suffix in {".csv", ".json", ".yaml", ".md", ".ipynb"}:
            raw = path.read_bytes()
            if b"\r\n" in raw:
                path.write_bytes(raw.replace(b"\r\n", b"\n"))
        entries[path.relative_to(ROOT).as_posix()] = {**run, "sha256": sha(path)}
    save(index, entries)


def log(run, message):
    event = datetime.now(UTC).isoformat()
    with (DOCS / "EXPERIMENT_LOG.md").open("a", encoding="utf-8") as f:
        f.write(
            f"\n## {event}\n\n`{run['command']}` at `{run['commit']}` "
            f"(run started {run['utc']})\n\n{message}\n"
        )
