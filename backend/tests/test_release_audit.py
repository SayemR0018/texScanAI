import numpy as np
import pytest
import yaml

from ml import audit_fabric, audit_stitch
from ml.common import save
from scripts.replay_results import box_matrix, coco_ap, records, resample


@pytest.mark.parametrize(
    "row", ["9 .5 .5 .1 .1", "1 nan .5 .1 .1", "0 .2 .3 .1 0", "0 1.1 .3 .1 .1"]
)
def test_malformed_box_is_not_silently_clipped(row, tmp_path):
    path = tmp_path / "label.txt"
    path.write_text(row)
    with pytest.raises(ValueError):
        audit_fabric.read_boxes(path, 9)


def test_wrong_training_names_are_not_overwritten(tmp_path, monkeypatch):
    root = tmp_path / "BDFD9_v3"
    root.mkdir()
    monkeypatch.setattr(audit_fabric, "FABRIC", tmp_path)
    cfg = {
        "names": {0: "Horizontal LineMark"},
        "nc": 1,
        "train": "train",
        "val": "valid",
        "test": "test",
    }
    (root / "data.yaml").write_text(yaml.safe_dump(cfg))
    audit_fabric.yaml_config()
    path = tmp_path / "data.yaml"
    bad = path.read_text().replace("Horizontal", "Vertical")
    path.write_text(bad)
    with pytest.raises(ValueError, match="differs"):
        audit_fabric.yaml_config(verify=True)
    assert path.read_text() == bad


def test_duplicate_link_and_thread_constraints_can_exclude_all_partitions():
    threads = dict(zip("ABCDEF", "010101", strict=True))
    counts = {code: [100, 100] for code in threads}
    with pytest.raises(ValueError, match="No admissible"):
        audit_stitch.select(counts, threads, {("A", "C")})
    _, groups, _ = audit_stitch.select(counts, threads, {("A", "B")})
    assert any(set(codes) == {"A", "B"} for codes in groups.values())


def test_replay_detects_changed_cache_input(tmp_path):
    file = tmp_path / "a"
    file.write_bytes(b"changed")
    save(
        tmp_path / "inputs.json",
        {"identity": {}, "files": [{"name": file.name, "sha256": "old"}]},
    )
    with pytest.raises(AssertionError):
        records(tmp_path, [file], {})


def test_coco_and_independent_wrong_class_and_duplicate_matching():
    box = [0.1, 0.2, 0.4, 0.6]
    rows = [
        {
            "targets": [{"class_id": k, "box": box}],
            "detections": [
                {"class_id": 0, "bbox_xyxy_norm": box, "confidence": score}
                for score in confidences
            ],
        }
        for k, confidences in [(0, [0.6, 0.9]), (1, [0.7]), (0, [0.1])]
    ]
    np.testing.assert_array_equal(
        box_matrix(rows, 2, 0.25), [[1, 0, 1], [1, 0, 0], [1, 0, 0]]
    )
    ap50, ap = coco_ap(rows, ["x", "y"])
    np.testing.assert_allclose(ap, ap50)
    np.testing.assert_allclose(ap, [(51 + 50 * 0.5) / 101, 0])


def test_bootstrap_keeps_a_missing_class_in_macro_average():
    y = np.array([0, 0, 0])
    ci = resample(y, y, 2)
    np.testing.assert_allclose(ci, [[1, 1], [0.5, 0.5], [1, 1], [0, 0]])
