# Fabric surface detector

**Intended use:** assist manual review of surface photographs resembling
the BDFD9 collection. Not for whole garments, segmentation, defect-free
certification or automated rejection.

**Lineage:** [COCO-initialized YOLO26s](results/fabric-E1-seed0/run.json),
fine-tuned on the official [BDFD9 v3 split](DATA_AUDIT.md). Photos:
Nath et al., CC BY 4.0. Code and detector: AGPL-3.0.
[Training settings](results/fabric-E1-seed0/args.yaml) and
[validation selection](results/fabric_selection.json) record the experiment.

**Interface:** EXIF orientation, RGB, bounded downscale and aspect-preserving
letterbox followed by CPU FP32 ONNX inference. The end-to-end head returns
class IDs, confidences and rectangles without an extra NMS pass. The
[operating point](results/fabric_operating_point.json) maximizes pooled
validation F1. A display slider cannot recover boxes below the transport
floor. See [metadata](../deploy/models/fabric_inference_config.json).

**Performance:** [held-out report](results/fabric_test_report.json),
[class intervals](results/fabric_per_class_ap.png),
[PR curves](results/fabric_pr_curve.png), [confusion](results/fabric_confusion_matrix.png)
and [failures](results/fabric_failure_cases.png). The smallest test bucket
had no matches. Yarn Dust produced frequent extras. Hole boxes sometimes
appear at DropStitch ends despite no direct class swaps in the matrix.

<!-- generated:start -->
On 142 test frames (162 targets), mAP50 was 85.54% and mAP50–95 was 47.05%. At 25% confidence: pooled F1 78.47%, macro-F1 82.49%. Hole accounted for 8 of 44 extra detections. Below 0.1% frame area, 0/2 targets were recalled. The AP scoring floor was 0.001; the transport floor is 0.10.
<!-- generated:end -->

Reproduced from the exported graph with a [second AP implementation](results/independent_replay.json).
The image bootstrap does not include site or training variation. A displayed
class label alone is not a match: the box must also overlap its target.

**Validity:** The [authors](https://doi.org/10.17632/z49cc7zvfc.3) report
seven of nine classes from one factory each, a single visit and handset
per factory, and ambiguity between Hole and DropStitch. They report Cohen's
kappa of 0.91 on a 100-image subset; that is annotation agreement, not model
performance. Device, factory and class are confounded; scores can overstate
transfer. Require independent site validation and human review.
