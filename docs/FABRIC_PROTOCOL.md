# Fabric experiment protocol

The project compares two model capacities at a common input size and one
higher-resolution version of the larger detector. The higher-resolution run
tests whether retaining more pixels is worth the additional compute for small
objects. Batch size is constrained by the local display GPU. Differences in
physical batch size and the trainer's automatic optimizer settings are possible
confounders, so the experiment is not a pure ablation. Each run archives the
actual trainer YAML and CSV. See [hardware and run log](EXPERIMENT_LOG.md)
and [split audit](DATA_AUDIT.md).

## Decision protocol and actual chronology

Only the primary detector selection and validation cutoff were committed
before the original test evaluation. The resolution probe and additional
seed attempts ran **after** that report, using validation, without changing
the winner. See [audit](EVALUATION_REPORT.md) and [log](EXPERIMENT_LOG.md).
Do not re-run these commands in the release checkout.

Run in Git Bash after setup:

```bash
source scripts/env.sh
python -m ml.training.train_fabric --benchmark
bash scripts/train_all.sh
python -m ml.training.train_fabric --freeze
python -m ml.training.compare_fabric
python -m ml.training.validate_fabric
git add docs/results docs/EXPERIMENT_LOG.md
git commit -m "Freeze the detector decision before testing"
# Optional validation-only diagnostics (separate training approval for repeats):
python -m ml.training.resolution_probe
python -m ml.training.repeat_fabric
```

Use a clean run directory for new experiments. `train_all.sh` skips completed
names; it does not resume a partially written checkpoint. The standalone
benchmark is a startup and memory check, **not** a candidate. A separate
`--check-benchmark` flag on the comparison and validation modules exercises
those paths with the benchmark checkpoint and validation images only. It
does not write a selection or operating point.

Select by the largest validation mAP50-95, breaking ties by mAP50 from
the trainer CSV, never by deployment latency or test scores. Freeze the
seed-zero choice and its weight hash in the experiment log. Repeat seeds
measure validation variability, not additional chances to choose a model.
For profiling, export a fixed-shape graph with `nms=False` and an explicit
maximum detection count. Measure CPU session execution only after warmup,
excluding file I/O, preprocessing and JSON serialization. Benchmark on the
same seeded subset of validation frames for every candidate. Parameter counts
describe the unfused training architecture; graph size describes inference.

As a secondary validation-only check after selection, compare detection recall
by normalized ground-truth area and by class at a common confidence of 0.25
and IoU of 0.50. Compare the two small-model input resolutions directly.
Knot and Yarn Dust are classes, not synonyms for tiny area: report both
breakdowns. The common cutoff may favor better-calibrated models; it is not
the optimized deployment cutoff. Do not change the winner based on this probe.

## Augmentation

The exact parameters are in `ml/training/train_fabric.py` and each run's
`args.yaml`. Left/right and up/down flips, scale and translation model framing
variations without exchanging fabric axes. Rotation, shear and perspective
are disabled. No transposition or quarter turns: those could swap horizontal
and vertical line marks. Mild exposure and saturation jitter simulate lighting;
limit hue drift because Oil Spot and Setup can be color-dependent. Mosaic
changes context and apparent size; close it at the end to return to natural
framing. No mixing, cut-and-paste, or channel swaps. The generic YAML also
contains classification settings that do not govern detection transforms.

## Operating point and evaluation convention

The trainer's validation scores choose the checkpoint. Deployment uses
EXIF-corrected RGB, aspect-preserving square letterbox and ONNX FP32, which
can differ from the trainer's validation batching and mixed precision.
Use that deployment pipeline to maximize pooled, class-aware validation F1
at IoU 0.50 on a one-percentage-point grid, favoring the higher threshold
on ties. The display floor is the lesser of 0.10 and the chosen value. The
floor is a UI transport limit, **not** the AP cutoff.

For scoring, retain up to the exported row limit down to confidence 0.001.
Greedily match by confidence to the best remaining same-class target per
image, separately at each IoU. Interpolate the precision envelope at 101
recall points, average over IoU 0.50 through 0.95 in 0.05 steps, and give
each represented class equal weight. No COCO area filtering, crowd flags,
or additional NMS. Use the same image resample across classes. Omit an
undefined class from its own interval; for the macro interval omit draws
missing any class and report effective counts. These percentile intervals
quantify image-sampling variation, not factory or training-seed uncertainty.
Closely related captures within a split may make intervals overconfident.

Annotation ambiguities and failures are reported after the freeze. No
threshold, seed, augmentation or checkpoint changes based on test errors.

For the confusion matrix, match correct classes first at IoU 0.50. Pair
remaining overlaps class-agnostically to distinguish misclassifications from
unmatched predictions and targets. Rows are actual classes. The background
row counts extra detections, not true negatives. Rank extra detections and
misclassifications by confidence. Rank misses by lowest same-class overlap
among saved predictions. The gallery prioritizes distinct frames and labels
the focal box in crowded scenes. A correct class with poor localization may
contribute both an extra detection and a missed target, even if it looks
plausible to a viewer.
