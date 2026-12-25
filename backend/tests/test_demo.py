"""Demo data are references, not a second source of inference results."""

import re
import sys

import pytest

from ml.common import DOCS, RESULTS, ROOT, read
from scripts import landing, measure_memory, qualitative_predictions, run_local


def test_demo_launch_cannot_record_over_existing_evidence(
    tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(run_local, "RESULTS", tmp_path)
    monkeypatch.setattr(sys, "argv", ["run_local", "--test", "--record"])
    monkeypatch.setattr(run_local, "preflight", lambda: pytest.fail("started services"))
    (tmp_path / "local_http.json").touch()
    with pytest.raises(SystemExit) as error:
        run_local.main()
    assert error.value.code == 2
    assert "without -Record" in capsys.readouterr().err


def test_preparation_commands_cannot_replace_release_outputs(tmp_path, monkeypatch):
    monkeypatch.setattr(landing, "ROOT", tmp_path)
    monkeypatch.setattr(qualitative_predictions, "ROOT", tmp_path)
    monkeypatch.setattr(qualitative_predictions, "RESULTS", tmp_path)
    monkeypatch.setattr(measure_memory, "RESULTS", tmp_path)
    assets = tmp_path / "frontend/src"
    assets.mkdir(parents=True)
    for path in (
        assets / "headlines.json",
        assets / "samples.json",
        tmp_path / "runtime_memory.json",
    ):
        path.touch()
    with pytest.raises(FileExistsError, match="already published"):
        landing.generate()
    with pytest.raises(FileExistsError, match="already published"):
        qualitative_predictions.run(prepare=False, record=True)
    with pytest.raises(FileExistsError, match="already recorded"):
        measure_memory.run(record=True)


def test_faculty_examples_and_fallback_files():
    guide = (DOCS / "DEMO_RUNBOOK.md").read_text(encoding="utf8")
    gallery = read(RESULTS / "qualitative_predictions.json")
    crops = {s["file"].split(".")[0]: s for s in gallery["stitch"]}
    for case, classes in {
        "K_00_001": ("Normal", "Broken stitch", False),
        "G_03_001": ("Pinched fabric", "Pinched fabric", False),
        "G_09_001": ("Bobbin thread pulling up", "Overlapped stitch", True),
    }.items():
        sample = crops[case]
        assert case in guide
        assert (sample["class"], sample["predicted"], sample["is_uncertain"]) == classes
    shots = re.findall(r"\]\((screenshots/[^)]+\.png)\)", guide)
    assert len(shots) >= 6
    for name in shots:
        assert (DOCS / name).is_file()
    viva = (DOCS / "VIVA_QA.md").read_text(encoding="utf8")
    assert len(re.findall(r"(?m)^\d+\. \*\*", viva)) >= 30


def test_public_copy_does_not_specify_unverified_stitch_hardware():
    for path in [
        ROOT / "README.md",
        ROOT / "frontend/src/main.tsx",
        DOCS / "MODEL_CARD_stitch.md",
        DOCS / "DATASETS.md",
        DOCS / "LIMITATIONS.md",
    ]:
        text = " ".join(path.read_text(encoding="utf8").lower().split())
        assert not re.search(
            r"raspberry pi|(?:one|single) (?:brother |sewing )?machine\b", text
        ), path
