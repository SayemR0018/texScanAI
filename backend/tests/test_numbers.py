import pytest

from ml.common import RESULTS, ROOT, read
from scripts.check_numbers import check_matrix, check_text
from scripts.render_results import blocks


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
