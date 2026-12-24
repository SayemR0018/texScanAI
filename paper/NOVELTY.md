# Candidate contributions vs repo evidence

Verdicts are based only on artifacts in the repo (see AUDIT.md).
"Partially" means the design exists but the comparative measurement does not;
such items may be stated only as design choices or honest negative results.

| # | Candidate contribution | Repo evidence (path → number) | Verdict |
|---|---|---|---|
| a | Leakage-controlled evaluation protocol | docs/DATA_AUDIT.md → official split, 0 cross-split SHA/pHash/group links, 7 reviewed near-dup pairs; ml/audit_stitch.py → fabric-disjoint 9418/2566/2581 split, 0 cross-fabric hash links; ml/evaluation/bootstrap_ci.py → 1000 image resamples, seed 0 | Supported. The leaky-vs-grouped inflation number does NOT exist (no comparison run) → that sub-claim is Not supported |
| b | Dataset-confounding analysis (class ↔ factory/device) | docs/results/fabric_test_report.json → per-factory/device breakdown; device == factory mapping exactly; F3 test = Setup only | Supported (descriptive quantification, not causal) |
| c | Orientation-aware augmentation design | args.yaml (degrees/shear/perspective=0, flips=0.5) + docs/FABRIC_PROTOCOL.md rationale (H/V LineMark orientation-defined) | Partially: design implemented and justified; no ablation exists → do NOT claim measured benefit |
| d | Hole vs DropStitch label ambiguity | test confusion matrix: 0 direct swaps; Hole = weakest class (AP50 0.568, AP50-95 0.234), 8 of its detections are extra predictions; failure gallery shows extra Hole boxes on DropStitch image BDFD9_0302 | Partially: reframed — ambiguity manifests as false positives and low AP, not as confusion swaps; may cite authors' annotation warning qualitatively |
| e | Resource-constrained end-to-end deployment | ORT CPU graphs + digests (deploy/models/*.json), parity tests (30 img/40 det; 30 crops, Δ<0.02), latency medians (fabric 381 ms fwd-only; stitch 25.8 ms), stateless upload path (no retention), IndexedDB history, local cold/warm smoke | Partially: everything local is supported; NO serverless deployment verified → claim "deployment-ready local system + measured local serving", document cloud blocker |
| f | Two-module framework + explicit scope statement | docs/LIMITATIONS.md, backend routes for both models, honest UI warnings; classifier Normal-recall=0 disclosed | Supported |
| g | Additional honest findings | (i) tiny-object failure: 0/2 test targets <0.1% area; (ii) classifier normal-class collapse despite high binary recall (0.998) — a concrete demonstration that grouped splits expose domain shift that random splits hide; (iii) same-run val→test agreement 0.848→0.855 mAP50 | Supported |

## Contribution list for the paper (must stay within this set)

1. A reproducible, leakage-controlled evaluation pipeline: audited official
   split for BDFD9 and a fabric-disjoint split for StitchingNet with
   automated hash/group checks, validation-only model selection, frozen
   operating points, and image-level bootstrap intervals. [a]
2. A quantified account of BDFD9 confounding: per-factory/device
   breakdowns show disjoint class subsets and an exact device↔factory
   correspondence, bounding how far the test estimate can generalize. [b]
3. Evidence that whole-fabric holdout changes conclusions: the classifier
   reaches 99.8% binary defect recall yet 0/432 Normal recall and
   macro-F1 0.299 on unseen fabrics — a measurable domain-shift and
   calibration failure (ECE 0.457). [a,f]
4. Detector error analysis: weakest classes localized (Hole AP50 0.568,
   Yarn Dust precision 0.529), label-ambiguity effect appears as false
   positives rather than confusion swaps, and sub-0.1%-area objects are
   missed entirely. [d,g]
5. A complete CPU-only serving path: NMS-free YOLO26 exported to ONNX
   with digest-verified staging, PyTorch↔ONNX parity tests, per-image
   latencies, and a stateless no-retention design with browser-side
   history. [e]

Deliberately NOT claimed: novel architecture, SOTA, orientation-ablation
effect, leaky-vs-grouped inflation figure, cloud cold-start, segmentation,
garment-level inspection, multi-seed test results.
