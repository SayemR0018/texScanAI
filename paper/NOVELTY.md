# Contribution boundaries

This is an applied evaluation of existing models. “Supported” means the
specified observation can be traced to this study, not that the method
is new. “Partially” separates measured evidence from an untested
explanation. Values and table rows are indexed in the
[claim map](CLAIMS_EVIDENCE.md).

## Supported

- **Split-aware evaluation and independent scoring.** The [surface audit](../docs/results/fabric_audit.json)
  checks official capture groups. The [crop audit](../docs/results/stitch_audit.json)
  and [split file](../ml/datasets/stitchingnet/splits.json) assign entire
  fabric–thread combinations to partitions. The [reporting replay](../docs/results/independent_replay.json)
  checks both scorers and the image bootstrap. These controls address
  known links; they do not prove independence of every physical sample.
- **Class–factory association.** The [source audit](../docs/EVALUATION_REPORT.md)
  and [factory breakdown](../docs/results/fabric_test_report.json) support
  descriptions of class support and differing within-site estimates.
  Factory, visit, handset and class are not independently varied. This is
  evidence of confounding, not proof of shortcut use.
- **A negative grouped-transfer result.** Compare the Normal row and
  calibration fields of the [crop report](../docs/results/stitch_test_report.json)
  with the binary matrix and retained counts in the replay. A classifier
  that rejects all observed normal crops is unsuitable for acceptance
  decisions. The cause cannot be assigned to fabric alone.
- **Distinct local tasks.** [Routes](../backend/app/main.py),
  [release metadata](../deploy/models), [live browser checks](../frontend/e2e/fabric.spec.ts)
  and [actual captures](../docs/screenshots) connect surface boxes and
  user-supplied stitch crops to separately loaded CPU graphs. The detector
  does not locate seams for the classifier.

## Partially

- **Orientation-aware augmentation.** The [saved configuration](../docs/results/fabric-E1-seed0/args.yaml)
  and [protocol](../docs/FABRIC_PROTOCOL.md) support the label-preservation
  rationale. No ablation evaluated whether it improved AP.
- **Hole and DropStitch ambiguity.** The [dataset record](https://doi.org/10.17632/z49cc7zvfc.3)
  warns about annotation ambiguity. We measured localization misses,
  extra predictions and no direct swaps at the selected point. The
  [example coordinates](../docs/results/qualitative_predictions.json)
  explain the mismatch on `BDFD9_0339.webp`. They cannot attribute the
  error to an annotator or estimate disagreement between raters.
- **Validation chronology.** Detector decisions have a separate pre-test
  commit. The stitch rule predates its evaluation and the value replays
  on validation, but the separate historical timestamp is unavailable.
  See [chronology](../docs/EVALUATION_REPORT.md#b-training-checkpoint-identity-and-chronology).
- **Export and service performance.** The [parity study](../docs/results/parity.json)
  supports decision agreement on a subset, not numerical identity. The
  strict stitch comparison failed on a crop; the later acceptance
  criterion is retrospective. [Memory](../docs/results/runtime_memory.json)
  and [request costs](../docs/DEPLOYMENT_EVIDENCE.md) are local measurements
  only. The serverless configuration is not deployment evidence.

## Not supported

No new architecture, external score ranking, gain over a random split,
causal handset effect, seed-averaged test result, controlled resolution
effect, production clearance, cloud cold start, segmentation or
whole-garment inspection is claimed. The [proposed orientation comparison](../docs/BLOCKERS.md)
requires approval and separate validation runs. It is future work.
