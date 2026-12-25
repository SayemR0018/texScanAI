# TexScan AI: localizing textile defects and testing stitch transfer

## Abstract

We studied two different visual inspection problems. An end-to-end detector
localized annotated fabric surface anomalies. A transfer-learned classifier
attempted to identify stitch conditions on previously unseen fabrics. The
detector captured useful evidence under the original collection conditions;
the classifier showed a large domain gap and failed to recognize normal
crops on the held-out fabrics. These outcomes support an interactive
teaching tool, not autonomous quality assurance.

## Problem and related work

Bounding boxes answer where an apparent defect lies; image classification
answers which label best describes a preselected crop. Neither task
establishes whether an assembled garment is acceptable. We selected
Nath et al.'s factory photographs for location supervision and Jung and
Kim's stitch crops for class supervision. The [data review](DATASETS.md)
includes bibliographic references, the StitchingNet transfer-learning paper,
and exclusions. Steel defects and synthetic textures lack domain agreement;
unverified garment collections lacked reliable access or provenance.
We do not compare scores across these incompatible benchmarks.

## Design and methods

The COCO-initialized detector's multiscale backbone and end-to-end head predict
class scores and boxes. Smaller capacity and higher resolution were tested
against the primary model. Model capacity and resolution trade off fine
detail against runtime and memory. [Actual device](hardware.json),
[per-run settings and logs](EXPERIMENT_LOG.md), [validation comparison](results/fabric_comparison.csv).
Different physical batches and automatic optimizer behavior prevent a pure
resolution ablation.

The [fabric audit](DATA_AUDIT.md) preserved author groups and official
partitions. The [manual review](DUPLICATE_REVIEW.md) distinguishes visual
similarity from leakage. Flips preserve the fabric axes, whereas quarter
turns could exchange line-mark labels. Mild HSV jitter limits color shifts.
Scale, mosaic and translation vary framing. The [protocol](FABRIC_PROTOCOL.md)
defines confidence matching, interpolation, whole-image resampling and validation
freezes. Evaluation uses exported CPU graphs and shared preprocessing,
not the mixed-precision trainer's validation implementation.

EfficientNet-B0 uses inverted bottleneck convolutions, squeeze-excitation
and a pooled classification head. ImageNet initialization reduces the need
to relearn generic features. [Whole-fabric assignment](DATA_AUDIT_stitching.md)
keeps correlated frames together and retains both thread types in each
partition. Train-only inverse class-frequency weights, label smoothing,
brightness/contrast jitter and flips were used; rotation and random crop
were excluded. The [saved configuration](results/stitch-b0-seed0/args.json)
specifies the head-only and full-network AdamW schedules and early stopping.
The best validation macro-F1 across both stages selects the checkpoint,
not the most recent epoch. The uncertainty threshold is the lower quintile
of validation maximum softmax. The saved decision agrees with the validation
cache. Its first Git commit also contains the test report, so an independent
pre-test timestamp for the actual values cannot be established.

## Results

<!-- generated:start -->
Fabric test: `fabric-E1-seed0`, scored by `bash scripts/evaluate_all.sh fabric` at `0f43cd31507933e84b086bfd8b16d8eeaaf9b805`.

| Experiment | Input | Epochs | Val mAP50 | Val mAP50-95 | Training (min) | CPU median (ms, validation) |
|---|---:|---:|---:|---:|---:|---:|
| fabric-E1-seed0 | 640 | 150 | 84.84% | 45.88% | 83.6 | 341.8 |
| fabric-E2-seed0 | 640 | 131 | 84.30% | 45.38% | 67.5 | 101.1 |
| fabric-E3-seed0 | 960 | 121 | 81.76% | 42.32% | 149.2 | 808.4 |

**142 test images, 162 targets**. 1,000 image resamples for 95% percentile intervals.

| Test metric | Estimate | Interval |
|---|---:|---:|
| mAP50 | 85.54% | 81.17% to 91.75% |
| mAP50-95 | 47.05% | 44.20% to 52.28% |

At the validation-selected confidence of 25%: precision 75.14%, recall 82.10%, F1 78.47%. 133 matches, 44 false positives and 29 misses. Original test ONNX Runtime CPU (1 thread, forward only, first call included): median 381.1 ms, p95 400.0 ms.

StitchingNet: `stitch-b0-seed0` scored by `bash scripts/evaluate_all.sh stitch` at `a71391a26574c539c5b10fda81700accb3b978cf`. Training took 36.9 min. Best validation macro-F1 42.50% at epoch 23.

| Held-out fabrics (2,581 crops) | Estimate | Image bootstrap interval |
|---|---:|---:|
| Accuracy | 29.79% | 28.01% to 31.46% |
| Macro-F1 | 29.92% | 28.27% to 31.49% |

Majority baseline accuracy: 16.74%. Defect-vs-normal AUROC: 0.5768; multiclass ECE: 0.4570. **Normal recall was 0.00%. Do not use this classifier for pass/fail decisions.** [Full classifier report](results/stitch_test_report.json).
<!-- generated:end -->

![Detector learning curves](results/fabric_training_curves.png)
![Classifier learning curves](results/stitch_training_curves.png)

### Detector interpretation

The nano configuration was faster but did not win the predeclared accuracy
comparison. Increasing resolution did not improve overall validation AP.
The [common-cutoff probe](results/fabric_resolution_probe.json) shows the
same recall on the smallest validation bucket across candidates and weaker
recall in the next bucket at higher resolution. Small supports and the
batch-size change preclude claiming a causal advantage.

![Ground truth and predictions](results/fabric_predictions_grid.png)
![Failure review](results/fabric_failure_cases.png)

`BDFD9_0302.webp` illustrates extra Hole predictions on a DropStitch.
`BDFD9_0339.webp` illustrates how an overlapping Hole box can still miss
the localization criterion. The [matrix](results/fabric_confusion_matrix.png)
has no direct Hole/DropStitch swaps at the frozen cutoff. This does not
disprove the authors' annotation warning. The detector missed Setup on
`BDFD9_1047.jpg` and `BDFD9_1043.jpg`. The [subgroup report](results/fabric_test_report.json)
shows that factory F3 contains only Setup on test whereas F4 includes
line marks and holes. Comparing factory AP as though class composition
were fixed would be misleading.

### Classifier interpretation

![Normalized class confusion](results/stitch_confusion_matrix.png)
![Class F1](results/stitch_per_class_f1.png)
![Binary receiver operating characteristic](results/stitch_roc.png)

The classifier exceeded the majority-class baseline in aggregate but
failed on Normal. Many normal examples became Overlapped stitch or Thread
sagging. In the [browser example](screenshots/stitch-inspect.png), a normal
crop is confidently marked Broken stitch. The binary rule thresholds the
sum of scores for all non-Normal classes, not the predicted class name.
It achieves high recall by flagging nearly all crops. AUROC evaluates
the ranking across thresholds. Separately, multiclass ECE measures the
support-weighted absolute gap between top-label accuracy and mean maximum
softmax in equal-width bins. The [report](results/stitch_test_report.json) includes
bin count, retained coverage and accuracy. Selecting high-confidence crops
did not make this a reliable screen.

## Validity, ethics and reproducibility

Intervals resample images, not factories, machines or fabrics. In particular
the narrow stitch intervals do not estimate variability over new textiles.
Similar frames within a partition reduce effective independence. The
detector has no background-only test scenes, so false positives per operating hour
cannot be inferred. Inference parity checks are independent implementation
checks, not another round of model selection. The original numerical
classifier parity test failed on one crop; the less strict decision check
passed. The [independent final replay](EVALUATION_REPORT.md) reproduced
the metrics. The restarted detector seed completed on validation. The
original interrupted run and the next incomplete seed are not reported
as trials; no stable seed-variance estimate is claimed. See
[artifact provenance](results/results_manifest.json) and the
[executed walkthrough](../notebooks/02_results_walkthrough.ipynb).

The backend retains no uploads. Browser-local thumbnails and JSON may
expose production details to anyone sharing the browser profile. Clear
history when appropriate and do not upload identifiable employees or
proprietary designs without permission. False rejects can waste material
or unfairly penalize operators; misses can ship damaged goods. Keep a
human responsible for decisions. Respect the non-commercial crop license.

Future work should collect cross-factory normals, independently adjudicate
ambiguous labels, sample harder negatives through active learning and
evaluate a new untouched holdout. Polygon supervision could support
segmentation. Buttons, button holes, dimensional checks and garment-wide
localization require new verified data. No external probe, RF-DETR baseline
or segmentation result is claimed.
