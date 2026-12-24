import csv
import json
from collections import Counter, defaultdict
from itertools import combinations

import imagehash
import matplotlib.pyplot as plt
import numpy as np
import yaml
from PIL import Image, ImageDraw

from ml.common import DOCS, FABRIC, RESULTS, provenance, read, register, save, sha

SPLITS = ("train", "valid", "test")
REFERENCE = dict(zip(SPLITS, [726, 220, 142]))


def yaml_config(*, verify=False):
    (original,) = FABRIC.glob("*/data.yaml")
    config = yaml.safe_load(original.read_text())
    if list(config["names"]) != list(range(config["nc"])):
        raise ValueError("Class IDs must be contiguous and in dataset order")
    for key in ("train", "val", "test"):
        config[key] = f"{original.parent.name}/{config[key]}"
    target = FABRIC / "data.yaml"
    if verify:
        if config != yaml.safe_load(target.read_text()):
            raise ValueError("Training YAML differs from the source dataset")
    else:
        target.write_text(yaml.safe_dump(config, sort_keys=False))
    return original.parent, list(config["names"].values())


def read_boxes(path, nc):
    boxes = []
    for line in path.read_text().splitlines():
        cls, *coords = line.split()
        c = int(cls)
        x, y, w, h = map(float, coords)
        if not (
            0 <= c < nc and 0 <= x <= 1 and 0 <= y <= 1 and 0 < w <= 1 and 0 < h <= 1
        ):
            raise ValueError(f"Invalid label {path}: {line}")
        boxes.append((c, x, y, w, h))
    return boxes


def distribution(values):
    return dict(
        zip(
            ["min", "p10", "median", "p90", "max"],
            np.percentile(values, [0, 10, 50, 90, 100]).tolist(),
        )
    )


def audit(*, verify=False):
    if not __debug__:
        raise RuntimeError("Run the audit with Python assertions enabled")
    run = provenance("python -m ml.audit_fabric")
    root, names = yaml_config(verify=verify)
    with (root / "dataset_metadata.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    metadata = {r["filename"]: r for r in rows}
    assert len(metadata) == len(rows)
    groups, hashes = defaultdict(set), defaultdict(set)
    areas, pixels, background, phash, edge = [], [], [], [], []
    split_counts, instances, coverage = {}, {}, {}
    factories, devices = {}, {}
    examples = {}
    for split in SPLITS:
        # Ultralytics stores its decoded disk cache beside the original images.
        paths = sorted(
            p for p in (root / split / "images").glob("*") if p.suffix != ".npy"
        )
        assert {p.name for p in paths} == {
            r["filename"] for r in rows if r["split"] == split
        }
        assert {p.stem for p in paths} == {
            p.stem for p in (root / split / "labels").glob("*.txt")
        }
        split_counts[split] = len(paths)
        inst, images = Counter(), Counter()
        factories[split], devices[split] = Counter(), Counter()
        for p in paths:
            r = metadata[p.name]
            assert r["group_id"]
            groups[r["group_id"]].add(split)
            hashes[sha(p)].add(split)
            factories[split][r["factory_id"]] += 1
            devices[split][r["device"]] += 1
            with Image.open(p) as im:
                im.load()
                assert im.size == (int(r["width"]), int(r["height"])), p
                pixels.append(im.width * im.height / 1e6)
                phash.append((split, p.name, int(str(imagehash.phash(im)), 16)))
            boxes = read_boxes(root / split / "labels" / f"{p.stem}.txt", len(names))
            assert len(boxes) == int(r["n_instances"]), p
            assert bool(boxes) != bool(int(r["is_background"])), p
            if not boxes:
                background.append(p.name)
            classes = [names[c] for c, *_ in boxes]
            assert set(classes) == set(filter(None, r["classes"].split(";"))), p
            inst.update(classes)
            images.update(set(classes))
            for c, x, y, w, h in boxes:
                areas.append(w * h)
                if min(x - w / 2, y - h / 2, 1 - x - w / 2, 1 - y - h / 2) < -1e-5:
                    edge.append(p.name)
                examples.setdefault(c, (p, boxes))
        instances[split], coverage[split] = inst, images
    assert all(len(s) == 1 for s in groups.values()), "Burst group crosses splits"
    assert all(len(s) == 1 for s in hashes.values()), "Exact duplicate crosses splits"
    close = sorted(
        ((a ^ b).bit_count(), p, q)
        for (s, p, a), (t, q, b) in combinations(phash, 2)
        if s != t and (a ^ b).bit_count() <= 4
    )
    assert not any(d == 0 for d, *_ in close), close
    report = {
        **run,
        "source": read(FABRIC / ".source.json"),
        "names": names,
        "split": split_counts,
        "instances": len(areas),
        "images_by_class": coverage,
        "instances_by_class": instances,
        "factory": factories,
        "device": devices,
        "background": background,
        "out_of_frame": edge,
        "megapixels": distribution(pixels),
        "relative_area": distribution(areas),
        "tiny_below_0.001": sum(a < 0.001 for a in areas),
        "groups": len(groups),
        "cross_split_sha256": 0,
        "cross_split_groups": 0,
        "cross_split_phash_distance_le_4": close,
        "matches_record": split_counts == REFERENCE and len(areas) == 1388,
    }
    if not report["matches_record"] or edge:
        raise ValueError("BDFD9 v3 inventory or box bounds do not match the release")
    if verify:
        return report
    result = RESULTS / "fabric_audit.json"
    save(result, report)
    grid = RESULTS / "fabric_labels.png"
    fig, axes = plt.subplots(3, 3, figsize=(12, 10), layout="constrained")
    for c, ax in enumerate(axes.flat):
        path, boxes = examples[c]
        with Image.open(path) as source:
            im = source.convert("RGB")
        im.thumbnail((600, 450))
        draw = ImageDraw.Draw(im)
        for k, x, y, w, h in boxes:
            if c == k:
                draw.rectangle(
                    (
                        (x - w / 2) * im.width,
                        (y - h / 2) * im.height,
                        (x + w / 2) * im.width,
                        (y + h / 2) * im.height,
                    ),
                    outline="#ff5733",
                    width=3,
                )
        ax.imshow(im)
        ax.axis("off")
        ax.set_title(f"{names[c]} / {path.stem}")
    fig.savefig(grid)
    plt.close(fig)
    hist = RESULTS / "fabric_distributions.png"
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
    for ax, data, label in zip(
        axes, [np.log10(areas), pixels], ["log10(box area fraction)", "Megapixels"]
    ):
        ax.hist(data, bins=30, color="#008681")
        ax.set_xlabel(label)
        ax.set_ylabel("Count")
    fig.savefig(hist)
    plt.close(fig)
    audit_doc = DOCS / "DATA_AUDIT.md"
    audit_doc.write_text(
        "# BDFD9 v3 audit\n\nOfficial split retained. Every image decoded and checked against metadata. "
        "Only author-marked backgrounds may have empty labels. Class IDs, YOLO coordinates, dimensions, "
        "instance counts, class membership, SHA-256, equal pHash and provenance groups checked. "
        "Small Hamming distances are review candidates, not proof of duplication. "
        "Tiny means under 0.1% of frame area. Original labels were not clipped or rewritten.\n\n"
        "![Distributions](results/fabric_distributions.png)\n\n![Training examples](results/fabric_labels.png)\n\n"
        "Nath et al., [BDFD9 v3](https://doi.org/10.17632/z49cc7zvfc.3), CC BY 4.0, resized with boxes.\n\n"
        f"```json\n{json.dumps(report, indent=2)}\n```\n",
        encoding="utf-8",
    )
    register(run, [grid, hist, result, audit_doc])
    print(report)


if __name__ == "__main__":
    audit()
