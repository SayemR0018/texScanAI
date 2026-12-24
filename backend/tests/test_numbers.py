from subprocess import CompletedProcess

import pytest

from ml.common import RESULTS, ROOT, read
from scripts import check_numbers
from scripts.check_numbers import check_matrix, check_text
from scripts.render_results import blocks


@pytest.mark.parametrize("fault", ["missing", "moved", "changed"])
def test_wrong_or_modified_freeze(monkeypatch, fault):
    def git(args, **kwargs):
        if args[1] == "rev-parse":
            value = "0" * 40 if fault == "moved" else check_numbers.FREEZE
            return CompletedProcess(args, int(fault == "missing"), stdout=value)
        assert args[1:4] == ["diff", "--quiet", check_numbers.FREEZE]
        assert {"docs/results", "docs/screenshots", "docs/hardware.json"} <= set(args)
        return CompletedProcess(args, 1)

    monkeypatch.setattr(check_numbers.subprocess, "run", git)
    with pytest.raises(ValueError, match="results-freeze"):
        check_numbers.check_freeze()


@pytest.mark.parametrize("name", ["fabric", "stitch"])
def test_confusion_matrix_drift_fails(name):
    report = read(RESULTS / f"{name}_test_report.json")
    check_matrix(report, name == "fabric")
    report["confusion"]["counts"][0][0] += 1
    with pytest.raises(ValueError, match="normalized confusion"):
        check_matrix(report, name == "fabric")


@pytest.mark.parametrize("name", list(blocks()))
def test_published_result_or_unsourced_addition_fails(name):
    source = (ROOT / name).read_text(encoding="utf8")
    expected = blocks()[name]
    check_text(name, source, expected, source)
    with pytest.raises(ValueError, match="render_results"):
        check_text(name, source.replace(expected, "changed"), expected, source)
    with pytest.raises(ValueError, match="numeric prose"):
        check_text(name, source + "\nAccuracy: 99.99%", expected, source)
