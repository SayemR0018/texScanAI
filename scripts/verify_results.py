"""Check saved evidence against the Git tree and its recorded generating revisions."""

import argparse
import hashlib
import subprocess

from ml.common import RESULTS, ROOT, read


def verify(committed):
    manifest = RESULTS / "results_manifest.json"
    entries = read(manifest)
    tracked = {
        p.relative_to(ROOT).as_posix()
        for p in RESULTS.rglob("*")
        if p.is_file() and p != manifest
    }
    missing = tracked - set(entries)
    if missing:
        raise ValueError(f"Missing provenance for {missing}")
    revisions = set()
    for file, entry in entries.items():
        path = ROOT / file
        if not path.resolve().is_relative_to(ROOT) or not path.is_file():
            raise FileNotFoundError(file)
        if not entry.get("command") or not entry.get("utc"):
            raise ValueError(f"Incomplete provenance: {file}")
        revisions.add(entry["commit"])
        data = path.read_bytes()
        if committed:
            stored = subprocess.check_output(["git", "show", f"HEAD:{file}"], cwd=ROOT)
            if stored != data:
                raise ValueError(f"Uncommitted changes: {file}")
        if hashlib.sha256(data).hexdigest() != entry["sha256"]:
            raise ValueError(f"Digest mismatch: {file}")
    for revision in revisions:
        subprocess.run(
            ["git", "cat-file", "-e", f"{revision}^{{commit}}"], cwd=ROOT, check=True
        )
    print(
        f"Verified {len(entries)} artifacts across {len(revisions)} generating commits."
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--committed", action="store_true")
    verify(parser.parse_args().committed)
