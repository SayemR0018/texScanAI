# Viva questions

Use the [generated results table](REPORT.md#results), [fabric test report](results/fabric_test_report.json)
and [stitch test report](results/stitch_test_report.json) for exact figures.

<!-- generated:start -->
On 142 test frames (162 targets), mAP50 was 85.54% and mAP50–95 was 47.05%. At 25% confidence: pooled F1 78.47%, macro-F1 82.49%. Hole accounted for 8 of 44 extra detections. Below 0.1% frame area, 0/2 targets were recalled. The AP scoring floor was 0.001; the transport floor is 0.10.

All 2,581 test crops: accuracy 29.79%, macro-F1 29.92%, Normal correct 0/432. The validation cutoff 0.303773 retained 2,370 crops (91.82%); accuracy there was 31.39%. The initial numerical parity criterion failed on 1 of 30 crops, with 0 decision changes.
<!-- generated:end -->

1. **Why separate models?** Surface photographs have location labels. The
   stitch collection labels entire crops, so it cannot supervise seam boxes.
2. **Why BDFD9 v3?** It supplies real factory images, instance rectangles,
   capture metadata and a documented grouped split.
3. **Why not combine the box and polygon directories?** They represent the
   same objects. Combining them would double-count instances.
4. **Why keep empty labels?** The authors explicitly identify background
   scenes. They are legitimate negative examples.
5. **Can the detector certify a roll?** No. The sample may omit defects,
   the detector misses some visible ones, and negatives are scarce.
6. **What prevents burst leakage?** We checked author groups, byte digests
   and perceptual hashes. The [recorded visual review](DUPLICATE_REVIEW.md)
   retained the close pairs. This cannot prove that every capture is independent.
7. **Why not rotate the detector inputs?** A quarter turn exchanges
   horizontal and vertical line marks without changing the stored class.
8. **Why restrict HSV jitter?** A strong color change could obscure the
   appearance of Oil Spot and Setup.
9. **What won model selection?** The small detector led validation
   mAP50-95. Lower CPU latency did not override that rule.
10. **Did more pixels help?** Not in aggregate here. The higher-resolution
    run also used a smaller physical batch, so the experiment is confounded.
11. **What is IoU?** Intersection area divided by union area. Poorly
    localized, high-confidence boxes may fail the overlap test.
12. **Why is mAP50 larger than mAP50-95?** The latter includes much
    stricter localization thresholds. A coarse box can pass only the former.
13. **Why select a confidence threshold separately?** AP summarizes a
    ranking. A display requires a particular trade-off; we maximized pooled
    validation F1, not test F1.
14. **Why resample images?** Boxes within an image are correlated. Image
    bootstrap preserves those relationships but not wider factory effects.
15. **Where are the Hole/DropStitch errors?** Extra Hole boxes appeared on
    a DropStitch example. No matched class swaps were observed at this
    operating point. See the failure gallery rather than assuming swaps.
16. **Why not random stitch frames?** Close captures from a sequence can be
    nearly interchangeable. Holding out fabrics tests transfer. No measured
    random-split comparison or penalty is claimed.
17. **Why did validation lag training?** The gap is consistent with
    overfitting and fabric shift. This study cannot isolate a single cause.
18. **What does macro-F1 capture?** It averages class F1 equally so a
    frequent label cannot dominate purely by its count.
19. **Did the classifier beat the majority baseline?** Yes in aggregate,
    but it never selected Normal correctly on the test fabrics.
20. **Can high binary recall be misleading?** Yes. Flagging almost every
    crop catches defects while also rejecting every normal test crop here.
    The binary score sums the non-Normal probabilities; the uncertainty
    warning uses only the largest individual class probability.
21. **Is the uncertainty flag calibrated?** No. It is selected by validation
    confidence quantile, and the held-out calibration error is substantial.
22. **Why ONNX Runtime?** It serves both exported graphs on CPU without
    the training frameworks. The release digest checks model identity.
23. **Are PyTorch and ONNX bit-identical?** No. We require matched
    detections and close probabilities. An unusually sensitive stitch crop
    exceeded a stricter diagnostic, without changing the predicted class.
24. **How do boxes stay aligned?** We invert integer letterbox padding and
    rounded resize dimensions relative to the EXIF-oriented original.
25. **Where are uploads stored?** They are processed in memory. Only the
    browser keeps a thumbnail and the response in IndexedDB.
26. **Does CORS authenticate users?** No. It controls browser cross-origin
    access; it is not a substitute for authentication or quota control.
27. **Why not sell this as an inspection service?** StitchingNet has a
    non-commercial license and neither model has deployment-site validation.
28. **What would you do next?** Gather independent factories and machines,
    adjudicate ambiguous labels and evaluate a new frozen release on fresh
    data rather than optimize against these test images.
29. **Why YOLO26?** We needed a box detector with available COCO weights,
    capacity variants and an exported end-to-end head. This choice worked
    within the local GPU constraint. We did not prove architectural superiority.
30. **What is new?** An auditable evaluation and teaching system for these
    two tasks, not a new neural network or a comparison with outside scores.
31. **What if the panel asks for proof of selection before test?** Show the
    [chronology](EVALUATION_REPORT.md). Detector decisions were separately
    committed. The classifier policy predates test scoring; the selected
    values and results appeared together. That evidentiary gap remains.
32. **How were the scores checked?** An isolated ONNX replay used the same
    images. COCOeval and a separate matcher checked the detector; direct
    counts, rank-based AUROC and scikit-learn checked the classifier.
33. **Did you look at the test data again?** Yes, for final reproduction,
    parity, error analysis and labeled demonstrations. No new threshold
    or model was chosen. A subsequent study needs a new holdout.
34. **Why not infer the best factory from the table?** Class mix differs,
    some defects occur at one site only, and site and handset covary.
    Scores over different represented classes do not isolate a site effect.
35. **Are the confidence intervals reliable for a new machine?** No.
    Whole-image resampling retains within-image box dependence but cannot
    estimate new-factory or new-fabric variance. Related captures can make
    these intervals too narrow.
36. **Was rotation ablated?** No. Avoiding axis swaps is a label-preserving
    design decision, not an observed improvement. A controlled study would
    need explicit label remapping and approval.
37. **Are these public serverless timings?** No. [Recorded latency](DEPLOYMENT_EVIDENCE.md)
    is local. A fresh Uvicorn process includes imports and model loading;
    it cannot predict provider provisioning or network latency.
38. **Why doesn't the slider change the dashboard?** It filters the current
    view. History retains the original API output and default cutoff so the
    counts do not change silently. The PNG uses visible boxes.
39. **Does a high stitch score mean the model is right?** No. Show
    `K_00_001.jpg`: the reference is Normal, but the top class is Broken
    stitch without an uncertainty flag. The softmax score is not a guarantee.
40. **How should we handle a blank image result?** Inspect manually.
    `BDFD9_1047.jpg` has a Setup annotation but no displayed box.
    The surface test has no background-only scenes for a specificity study.
