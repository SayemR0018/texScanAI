from types import SimpleNamespace

import pytest

from ml import common
from ml.training import train_fabric, train_stitch
from scripts.check_release import RAW, findings
from scripts.smoke_test import origin


def test_uncommitted_point_is_not_pretest_evidence(tmp_path, monkeypatch):
    monkeypatch.setattr(common, "ROOT", tmp_path)
    monkeypatch.setattr(common, "DOCS", tmp_path)
    path = tmp_path / "not-committed.json"
    path.write_text("{}")
    with pytest.raises(RuntimeError, match="Commit the validation decision"):
        common.require_pretest_commit(path)


def test_training_cannot_replace_archived_evidence(tmp_path, monkeypatch):
    for module in (train_stitch, train_fabric):
        monkeypatch.setattr(module, "RUNS", tmp_path / "empty")
    with pytest.raises(FileExistsError):
        train_fabric.train(
            SimpleNamespace(suffix="", seed=0, benchmark=False, experiment="E1")
        )
    with pytest.raises(FileExistsError):
        train_stitch.train(24, 0)
    assert not list(tmp_path.iterdir())


def test_redacted_guard_and_exclusions():
    assert findings(b"ghp_" + b"x" * 36) == ["service-key"]
    assert findings(b"client_secret=" + b"x" * 20) == ["literal-credential"]
    assert findings(b"MODAL_TOKEN_SECRET=${MODAL_TOKEN_SECRET}") == []
    assert RAW.search("deploy/models/stitch.onnx")
    assert RAW.search(".env.production")
    assert not RAW.search(".env.example")
    assert not RAW.search("ml/datasets/stitchingnet/splits.json")


def test_evidence_only_accepts_origins():
    assert origin("http://127.0.0.1:8000/") == "http://127.0.0.1:8000"
    for url in (
        "https://example.org/path",
        "https://x@example.org",
        "https://example.org?q=x",
        "http://example.org",
    ):
        with pytest.raises(ValueError):
            origin(url)
