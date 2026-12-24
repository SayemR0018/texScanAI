# Limits of use

Module A detects fabric surface defects, not garments. Module B targets
close-up sewing-stitch crops from a Raspberry Pi camera, eleven fabrics and
one sewing machine. Neither is a whole-garment inspector. No verified open
dataset was available for missing buttons, button-hole defects, garment
measurements or dimension checks, or whole-garment defect localization.
They are future work, not supported features.

## Evidence from held-out fabric images

In the [gallery](results/fabric_failure_cases.png), the model drew extra Hole
boxes at the ends of a DropStitch on `BDFD9_0302.webp`. On `BDFD9_0339.webp`,
the predicted Hole did not match the reference sufficiently even though it
was in the same vicinity. These errors did not produce an off-diagonal
Hole/DropStitch pair in the [matrix](results/fabric_confusion_matrix.png):
overlapping detections with poor localization may instead count as extras
and misses. In `BDFD9_1047.jpg` and `BDFD9_1043.jpg`, visible Setup defects
had no displayed prediction. The [test report](results/fabric_test_report.json)
also shows poor recall on the smallest area bucket; its support is too small
for a general conclusion. Yarn Dust and Vertical LineMark account for many
false positives. A blank result is not a quality certificate.

In the authors' [dataset](DATASETS.md), most classes are specific to
one factory each. Capture session, device and class are confounded. Subgroup scores involve
different classes, so they cannot establish handset or factory effects.
Image bootstrap intervals do not cover training variance or distribution
shift. The small test partition contains no background-only scenes. Real deployment would need a
separate factory-level study with representative defect-free production,
measurement of false alarms and a human escalation policy.

StitchingNet is non-commercial. A fabric holdout reduces leakage between
similar frames but does not test new sewing machines or isolate thread
effects. Softmax is not a guarantee of correctness on an unfamiliar image.
The [actual held-out evaluation](results/stitch_test_report.json) found no
correct normal predictions, even though aggregate accuracy exceeded the
majority baseline. Domain shift is plausible, not isolated experimentally.
The classifier's selected values have no separate pre-test commit. The
stricter numerical parity diagnostic also failed for a crop; see the
[independent audit](EVALUATION_REPORT.md). Do not rely on this classifier
to accept or reject work.
