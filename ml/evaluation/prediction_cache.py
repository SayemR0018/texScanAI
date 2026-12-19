"""Checkpoint each inference independently so report generation is replayable."""

from pathlib import Path

from ml.common import read, save, sha


def predict_once(directory: Path, identity: dict, paths, predict):
    """Reuse only records from this model, preprocessing, split and ordered input set."""
    directory.mkdir(exist_ok=True, parents=True)
    paths = list(paths)
    files = [{"name": p.name, "sha256": sha(p)} for p in paths]
    manifest = directory / "inputs.json"
    expected = {"identity": identity, "files": files}
    if manifest.exists():
        if read(manifest) != expected:
            raise ValueError("Cached inputs differ; refusing to mix evaluation runs")
    else:
        save(manifest, expected)

    results = []
    for i, path in enumerate(paths):
        dest = directory / f"{i:05d}.json"
        if not dest.exists():
            save(dest, {"filename": path.name, **predict(path)})
        item = read(dest)
        if item["filename"] != path.name:
            raise ValueError(f"Mismatched cached prediction at {dest}")
        results.append(item)
    return results
