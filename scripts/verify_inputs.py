"""Read-only release audit: compare local archives, splits, histories and weights.

Does not train, tune, export or call the test evaluator. Run with the ML venv.
"""

import ast
import csv
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from zipfile import ZipFile

import numpy as np
import onnx
import yaml
from ultralytics import YOLO

from ml import audit_fabric, audit_stitch
from ml.common import (
    CHECKPOINTS,
    DATA,
    FABRIC,
    MODELS,
    RESULTS,
    RUNS,
    STITCH,
    read,
    sha,
)
from ml.training.train_fabric import AP, AP50, COCO_WEIGHTS, EXPERIMENTS
from ml.training.train_stitch import DIGEST, PRETRAINED, RUN_ID
from scripts.download_data import BDFD_HASH


def verify_archive(archive, root, digest):
    assert sha(archive) == digest, archive.name
    names = set()
    with ZipFile(archive) as source:
        for entry in source.infolist():
            if entry.is_dir() or entry.filename.startswith("__MACOSX/"):
                continue
            target = (root / entry.filename).resolve()
            assert target.is_relative_to(root) and target not in names, entry.filename
            names.add(target)
            with source.open(entry) as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == sha(
                    target
                ), target
    print(
        archive.name, "archive and extracted file digests OK:", len(names), flush=True
    )


def compare_audit(module, name):
    result = json.loads(json.dumps(module.audit(verify=True)))
    expected = read(RESULTS / f"{name}_audit.json")
    for key in ("commit", "utc"):
        result.pop(key)
        expected.pop(key)
    assert expected == result, [k for k in expected if expected[k] != result.get(k)]
    return result


def datasets():
    raw = DATA / "raw"
    marker = read(FABRIC / ".source.json")
    assert marker["record"] == ["z49cc7zvfc", 3] and marker["file_sha256"] == BDFD_HASH
    outer = raw / "bdfd9-3.zip"
    if outer.exists():
        assert sha(outer) == marker["archive_sha256"]
        with ZipFile(outer) as wrapper:
            (entry,) = [p for p in wrapper.namelist() if p.endswith("BDFD9_v3.zip")]
            with wrapper.open(entry) as stream:
                assert hashlib.file_digest(stream, "sha256").hexdigest() == BDFD_HASH
    inner = next(raw.glob("BDFD9_v3*.zip"))
    verify_archive(inner, FABRIC, BDFD_HASH)
    fabric = compare_audit(audit_fabric, "fabric")
    root = FABRIC / "BDFD9_v3"
    provenance = read(root / "split_provenance.json")
    assert fabric["groups"] == provenance["n_groups"]
    assert fabric["split"] == provenance["split_counts"]
    classes = (root / "classes.txt").read_text().splitlines()
    assert classes == [f"{i} {name}" for i, name in enumerate(fabric["names"])]
    assert fabric["background"] == ["BDFD9_0051.webp", "BDFD9_1011.jpg"]
    print(
        "BDFD9 v3",
        fabric["split"],
        "instances",
        fabric["instances"],
        "groups",
        fabric["groups"],
        "cross-split groups/SHA",
        fabric["cross_split_groups"],
        fabric["cross_split_sha256"],
        "close pairs",
        len(fabric["cross_split_phash_distance_le_4"]),
        "intentional backgrounds",
        fabric["background"],
        flush=True,
    )
    sites, phones = defaultdict(set), defaultdict(set)
    with (root / "dataset_metadata.csv").open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            for name in filter(None, row["classes"].split(";")):
                sites[name].add(row["factory_id"])
            phones[row["factory_id"]].add(row["device"])
    print("Factories by class:", {k: sorted(v) for k, v in sorted(sites.items())})
    print("Phones by factory:", dict(sorted(phones.items())))
    marker = read(STITCH / ".source.json")
    assert marker["record"] == ["6tdthsjgfc", 1]
    verify_archive(raw / "stitchingnet-1.zip", STITCH, marker["archive_sha256"])
    stitch = compare_audit(audit_stitch, "stitch")
    for split, counts in stitch["split_counts"].items():
        actual = np.bincount([c for _, c in audit_stitch.samples(split)])
        assert actual.tolist() == counts and actual.min() > 0
    print(
        "StitchingNet",
        stitch["images"],
        "fabrics",
        stitch["fabrics"],
        "cross-fabric hash links",
        len(stitch["cross_fabric_hash_links"]),
        "minimum per split/class",
        min(map(min, stitch["split_counts"].values())),
    )


def history(name, config):
    archived = RESULTS / name
    local = RUNS / name
    run = read(archived / "run.json")
    for filename in (config, "results.csv"):
        assert (archived / filename).read_text() == (local / filename).read_text(), (
            filename
        )
    with (local / "results.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream, skipinitialspace=True))
    assert [int(r["epoch"]) for r in rows] == list(range(1, run["epochs"] + 1))
    assert run["wall_s"] > 0 and run["run_id"] == name
    weight = local / "weights/best.pt"
    assert sha(weight) == run["checkpoint_sha256"]
    return run, rows, weight


def training():
    selection = read(RESULTS / "fabric_selection.json")
    profiles = read(RESULTS / "fabric_comparison.json")["candidates"]
    eligible = []
    orientation = {
        "degrees": 0,
        "shear": 0,
        "perspective": 0,
        "flipud": 0.5,
        "fliplr": 0.5,
        "mosaic": 1,
        "mixup": 0,
        "copy_paste": 0,
        "cutmix": 0,
        "bgr": 0,
        "translate": 0.1,
        "scale": 0.5,
        "hsv_h": 0.01,
        "hsv_s": 0.3,
        "hsv_v": 0.25,
    }
    for path in sorted(RESULTS.glob("fabric-*/run.json")):
        name = path.parent.name
        run, rows, weight = history(name, "args.yaml")
        args = yaml.safe_load((path.parent / "args.yaml").read_text())
        variant, side = EXPERIMENTS[run["experiment"]]
        assert args["imgsz"] == side and args["seed"] == run["seed"]
        assert args["task"] == "detect" and args["split"] == "val" and not args["nms"]
        assert args["pretrained"] and args["deterministic"] and not args["resume"]
        assert all(args[k] == v for k, v in orientation.items()) and not args.get(
            "augmentations"
        )
        assert args["close_mosaic"] == min(10, args["epochs"] - 1)
        initial = CHECKPOINTS / Path(args["model"].replace("\\", "/")).name
        assert sha(initial) == run["pretrained_sha256"] == COCO_WEIGHTS[variant]
        best = max(rows, key=lambda r: (float(r[AP]), float(r[AP50])))
        assert int(best["epoch"]) == run["best_epoch"]
        assert (float(best[AP]), float(best[AP50])) == (
            run["val_map"],
            run["val_map50"],
        )
        # Load only the local, hash-checked training artifact. Ultralytics strips epoch
        # to -1 on finalization, but preserves the checkpoint's own validation fitness.
        ckpt = YOLO(str(weight)).ckpt
        assert ckpt["train_metrics"]["fitness"] == run["val_map"]
        assert ckpt["train_metrics"][AP50] == run["val_map50"]
        assert ckpt["train_args"]["seed"] == run["seed"]
        print(
            name,
            run["gpu"],
            run["wall_s"],
            "s; epochs/best",
            len(rows),
            run["best_epoch"],
            "fitness",
            run["val_map"],
            ckpt["train_args"]["optimizer"],
            ckpt["train_args"]["lr0"],
            "augmentation OK",
            flush=True,
        )
        if run["benchmark"] or run["seed"]:
            continue
        eligible.append(run)
        (profile,) = [p for p in profiles if p["run_id"] == name]
        graph = weight.with_suffix(".onnx")
        assert sha(graph) == profile["onnx_sha256"]
        meta = {p.key: p.value for p in onnx.load(graph).metadata_props}
        assert meta["checkpoint_sha256"] == run["checkpoint_sha256"]
        assert (
            list(ast.literal_eval(meta["names"]).values())
            == read(RESULTS / "fabric_audit.json")["names"]
        )
    assert eligible == selection["candidates"] and len(eligible) == len(EXPERIMENTS)
    assert selection["selected"] == max(
        eligible, key=lambda r: (r["val_map"], r["val_map50"])
    )
    for name in ("fabric-E1-seed1", "fabric-E1-seed2"):
        if (RUNS / name).exists() and not (RESULTS / name / "run.json").exists():
            with (RUNS / name / "results.csv").open() as stream:
                row = list(csv.DictReader(stream))[-1]
            print(
                name,
                "INCOMPLETE: final CSV epoch",
                row["epoch"],
                "trainer seconds",
                row["time"],
            )
    run, rows, _ = history(RUN_ID, "args.json")
    assert sha(CHECKPOINTS / PRETRAINED) == run["pretrained_sha256"] == DIGEST
    assert sha(audit_stitch.SPLITS) == run["split_sha256"]
    train = np.array(read(RESULTS / "stitch_audit.json")["split_counts"]["train"])
    np.testing.assert_array_equal(
        run["class_weights"], train.sum() / (len(train) * train)
    )
    best = max(rows, key=lambda r: float(r["valid_macro_f1"]))
    assert run["best_epoch"] == int(best["epoch"])
    assert run["val_macro_f1"] == float(best["valid_macro_f1"])
    print(
        RUN_ID,
        run["device"],
        run["wall_s"],
        "s; epochs/best",
        len(rows),
        run["best_epoch"],
        "validation macro-F1",
        run["val_macro_f1"],
    )
    for module, choice in (("fabric", selection["selected"]), ("stitch", run)):
        info = read(MODELS / f"{module}_inference_config.json")
        report = read(RESULTS / f"{module}_test_report.json")
        point = read(RESULTS / f"{module}_operating_point.json")
        graph = MODELS / f"{module}.onnx"
        assert (
            info["training"] == choice
            and info["version"] == report["run_id"] == choice["run_id"]
        )
        assert report == read(MODELS / f"{module}_test_report.json")
        assert (
            sha(graph)
            == info["sha256"]
            == point["onnx_sha256"]
            == report["onnx_sha256"]
        )
        assert sha(graph) == sha(RUNS / choice["run_id"] / "weights/best.onnx")
        assert info["threshold"] == point["threshold"] == report["threshold"]
        assert choice["utc"] < point["utc"] < report["utc"]
        if module == "fabric":
            assert report["selection_sha256"] == sha(RESULTS / "fabric_selection.json")
            assert report["operating_point_sha256"] == sha(
                RESULTS / "fabric_operating_point.json"
            )
        else:
            assert point["checkpoint_sha256"] == choice["checkpoint_sha256"]
        print(
            module, "matched release:", choice["run_id"], point["threshold"], sha(graph)
        )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", choices=("data", "training"))
    args = parser.parse_args()
    if not __debug__:
        parser.error("Python assertions are required")
    if args.only != "training":
        datasets()
    if args.only != "data":
        training()
