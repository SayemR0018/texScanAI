"""Image-local matching for AP and validation operating-point selection."""

from dataclasses import dataclass

import numpy as np

IOUS = np.linspace(0.5, 0.95, 10)
RECALL_GRID = np.linspace(0, 1, 101)


def iou_matrix(boxes, targets):
    boxes = np.asarray(boxes, dtype=float).reshape(-1, 4)
    targets = np.asarray(targets, dtype=float).reshape(-1, 4)
    left = np.maximum(boxes[:, None, :2], targets[None, :, :2])
    right = np.minimum(boxes[:, None, 2:], targets[None, :, 2:])
    overlap = np.maximum(right - left, 0).prod(axis=2)
    box_area = np.maximum(boxes[:, 2:] - boxes[:, :2], 0).prod(axis=1)
    target_area = np.maximum(targets[:, 2:] - targets[:, :2], 0).prod(axis=1)
    return overlap / np.maximum(box_area[:, None] + target_area - overlap, 1e-12)


def match(detections, targets, thresholds=IOUS, class_aware=True):
    """Return GT indices per prediction and IoU; -1 means unmatched."""
    matches = np.full((len(detections), len(thresholds)), -1, dtype=int)
    if not detections or not targets:
        return matches
    iou = iou_matrix(
        [d["bbox_xyxy_norm"] for d in detections], [t["box"] for t in targets]
    )
    if class_aware:
        classes = np.asarray([d["class_id"] for d in detections])
        iou[classes[:, None] != [t["class_id"] for t in targets]] = 0
    order = sorted(range(len(detections)), key=lambda i: -detections[i]["confidence"])
    available = np.ones((len(targets), len(thresholds)), dtype=bool)
    for i in order:
        if iou[i].max() < min(thresholds):
            continue
        for j in np.argsort(-iou[i], kind="stable"):
            eligible = (
                (iou[i, j] >= np.asarray(thresholds))
                & available[j]
                & (matches[i] == -1)
            )
            matches[i, eligible] = j
            available[j, eligible] = False
            if (matches[i] >= 0).all():
                break
    return matches


def operating_metrics(tp, predicted, actual):
    return {
        "tp": int(tp),
        "fp": int(predicted - tp),
        "fn": int(actual - tp),
        "precision": float(tp / predicted) if predicted else 0.0,
        "recall": float(tp / actual) if actual else 0.0,
        "f1": float(2 * tp / (predicted + actual)) if predicted + actual else 0.0,
    }


@dataclass
class Rankings:
    # Within each image prediction order is fixed before any image resampling.
    image: np.ndarray
    scores: np.ndarray
    correct: np.ndarray
    truth: np.ndarray

    def metrics(self, threshold):
        mask = self.scores >= threshold
        return operating_metrics(
            self.correct[mask, 0].sum(), mask.sum(), self.truth.sum()
        )

    def ap(self, multiplicity=None):
        """101-point interpolated AP; resample whole images, not individual boxes."""
        if multiplicity is None:
            total = self.truth.sum()
            hits = self.correct
        else:
            total = self.truth @ multiplicity
            hits = np.repeat(self.correct, multiplicity[self.image], axis=0)
        if not total:
            return None
        cumulative = hits.cumsum(axis=0)
        precision = cumulative / np.arange(1, 1 + len(hits))[:, None]
        envelope = np.maximum.accumulate(precision[::-1], axis=0)[::-1]
        padded = np.vstack((envelope, np.zeros(len(IOUS))))
        recall = cumulative / total
        sampled = np.stack(
            [
                padded[np.searchsorted(recall[:, i], RECALL_GRID), i]
                for i in range(len(IOUS))
            ]
        )
        return sampled.mean(axis=1), sampled[0]


def rankings(records, nc):
    counts = np.zeros((len(records), nc), dtype=int)
    images, scores, labels, correct = [], [], [], []
    for i, item in enumerate(records):
        targets, detections = item["targets"], item["detections"]
        for t in targets:
            counts[i, t["class_id"]] += 1
        for d in detections:
            images.append(i)
            scores.append(d["confidence"])
            labels.append(d["class_id"])
        correct.extend(match(detections, targets) >= 0)
    order = np.argsort(-np.array(scores), kind="stable")
    indices = np.array(images, dtype=int)
    classes = np.array(labels, dtype=int)
    scores = np.asarray(scores)
    hits = np.array(correct, dtype=bool).reshape(-1, len(IOUS))

    def subset(rows, truth):
        return Rankings(indices[rows], scores[rows], hits[rows], truth)

    return subset(order, counts.sum(axis=1)), [
        subset(order[classes[order] == k], counts[:, k]) for k in range(nc)
    ]


def choose_threshold(validation):
    candidates = [
        {"threshold": i / 100, **validation.metrics(i / 100)} for i in range(1, 100)
    ]
    best = max(candidates, key=lambda item: (item["f1"], item["threshold"]))
    if best["tp"] == 0:
        raise ValueError("No validation true positives at any display threshold")
    return {**best, "conf_floor": min(0.1, best["threshold"]), "sweep": candidates}
