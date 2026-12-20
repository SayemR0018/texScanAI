# Stitch quality classifier

**Research only. Do not use for automatic pass/fail or as a normality
screen.** On the held-out fabrics, no normal crop received the correct top
class. The binary operating point also flags nearly everything as defective.
An uncertainty warning cannot compensate for overconfident mistakes.

**Scope:** single-label close-up stitch crops captured under the conditions
of [StitchingNet v1](https://doi.org/10.17632/6tdthsjgfc.1), Jung and Kim,
CC BY-NC 4.0. Not trained for whole garments or bounding boxes. A single
machine, fixed capture setup and thread/fabric confounding limit transfer.

**Lineage:** torchvision EfficientNet-B0, ImageNet initialization, new
classification layer. The feature extractor and its running statistics
are held fixed during the head-only stage, then optimized jointly.
[Training configuration](results/stitch-b0-seed0/args.json),
[epoch log](results/stitch-b0-seed0/results.csv), [class order and partition](DATA_AUDIT_stitching.md).

**Inference:** orient, convert to RGB, resize to the crop input and normalize
by the saved ImageNet channel statistics. The ONNX graph returns logits.
Softmax ranks classes; one minus Normal supplies the binary score. The
[uncertainty threshold](results/stitch_operating_point.json) is a validation
quantile, not a calibrated probability guarantee. Scores include uncertain
predictions. [Evaluation](results/stitch_test_report.json),
[confusion](results/stitch_confusion_matrix.png), [ROC](results/stitch_roc.png).

**Recommendation:** collect more independent fabrics, repeat machines and
balanced normal/defective examples. Establish a fresh holdout before any
new modeling or calibration. Preserve this release as a negative result.
