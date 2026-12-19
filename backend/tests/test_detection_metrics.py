"""Analytic geometry cases for the scorer, not substitutes for inference tests."""

import numpy as np
import pytest

from ml.evaluation.bootstrap_ci import intervals
from ml.evaluation.detection import choose_threshold, match, rankings
from ml.evaluation.error_analysis import errors


def rectangle(start=0, label=0, confidence=None):
    box = [start, 0, start + 0.5, 1]
    if confidence is None:
        return {"class_id": label, "box": box}
    return {"class_id": label, "confidence": confidence, "bbox_xyxy_norm": box}


def test_confidence_order_and_iou_specific_matching():
    # The higher score has IoU 0.6, so the perfect box is a duplicate only at lower IoUs.
    targets = [rectangle()]
    predictions = [rectangle(confidence=0.8), rectangle(0.125, confidence=0.9)]
    assert match(predictions, targets, thresholds=[0.5, 0.75]).tolist() == [
        [-1, 0],
        [0, -1],
    ]
    wrong = [rectangle(label=1, confidence=0.99)]
    assert (match(wrong, targets) == -1).all()
    assert (match(wrong, targets, class_aware=False) == 0).all()


def test_background_false_positive_and_missed_target():
    records = [
        {"targets": [], "detections": [rectangle(confidence=0.99)]},
        {"targets": [rectangle()], "detections": [rectangle(confidence=0.8)]},
        {"targets": [rectangle()], "detections": []},
    ]
    micro, classes = rankings(records, 2)
    operating = choose_threshold(micro)
    assert operating["threshold"] == 0.8
    assert operating["f1"] == pytest.approx(0.5)
    assert np.allclose(classes[0].ap()[0], (51 / 101) * 0.5)
    assert classes[1].ap() is None
    assert np.allclose(classes[0].ap(np.array([0, 3, 0]))[0], 1)
    assert classes[0].ap(np.array([3, 0, 0])) is None


def test_bootstrap_preserves_all_boxes_in_sampled_image():
    record = {
        "targets": [rectangle(), rectangle(0.5)],
        "detections": [rectangle(confidence=0.7)],
    }
    _, classes = rankings([record, record], 1)
    ci = intervals(classes)
    assert ci["macro"]["n"] == 1000
    assert np.allclose(ci["macro"]["ap50"], 51 / 101)


def test_confusion_preserves_true_positives_before_pairing_class_errors():
    record = {
        "filename": "geometry",
        "targets": [dict(rectangle(), area=0.5), dict(rectangle(0.5), area=0.5)],
        "detections": [
            rectangle(label=1, confidence=0.99),
            rectangle(confidence=0.8),
            rectangle(0.5, label=1, confidence=0.7),
        ],
    }
    report = errors([record], ["A", "B"], 0.5)
    assert report["confusion"]["counts"] == [[1, 1, 0], [0, 0, 0], [0, 1, 0]]
    assert report["recall_by_area"][">=2%"]["recall"] == 0.5
