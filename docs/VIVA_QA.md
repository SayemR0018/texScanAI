# Viva questions

Use the [generated results table](REPORT.md#results), [fabric test report](results/fabric_test_report.json)
and [stitch test report](results/stitch_test_report.json) for exact figures.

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
   and perceptual hashes, then manually reviewed close pairs.
7. **Why not rotate the detector inputs?** A quarter turn exchanges
   horizontal and vertical line marks without changing the stored class.
8. **Why restrict HSV jitter?** A strong color change could obscure the
   appearance of Oil Spot and Setup.
9. **What won model selection?** The small 640-pixel model led validation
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
    nearly interchangeable. Holding out fabrics is more demanding.
17. **Why did validation lag training?** The gap is consistent with
    overfitting and fabric shift. This study cannot isolate a single cause.
18. **What does macro-F1 capture?** It averages class F1 equally so a
    frequent label cannot dominate purely by its count.
19. **Did the classifier beat the majority baseline?** Yes in aggregate,
    but it never selected Normal correctly on the test fabrics.
20. **Can high binary recall be misleading?** Yes. Flagging almost every
    crop catches defects while also rejecting nearly every normal crop.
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
