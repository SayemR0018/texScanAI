# Independent evaluation audit

Local verification, 24 December 2026, Windows, Python 3.12.3. Audit code:
`0b2bbd3`. Prediction and scoring are separate operations. No new training,
export, checkpoint selection, threshold change or data acquisition took place.
The test set was accessed **again for final reporting**. It is not a fresh
holdout for future development. PASS means the specified check passed, not
that the system is safe for automated inspection.

Run from the project root with the ML environment and locally retained
archives, runs, validation caches and ONNX files. A source-only clone can
verify the committed evidence, not reconstruct the private working directory.
Do not enable `-O`. The following outputs are condensed to the relevant
fields; full precision and class order are in the linked records.

## A. Data and splits

`python -B -u -m scripts.verify_inputs --only data` → exit 0. Both
`audit(verify=True)` paths rebuilt their reports in memory and compared
every field except the new invocation's commit and timestamp. The verifier
compared extracted file bytes to the archives, including the nested BDFD9
archive. It did not overwrite split assignments or labels.

- **PASS — BDFD9 v3.** Source record `z49cc7zvfc/3`; archive digest and
  nested file digest match [the audit](results/fabric_audit.json). Original
  `data.yaml`, `classes.txt`, derived training YAML and ONNX names agree.
  Train/valid/test: 726/220/142 frames, 955/271/162 instances, 1,388 in
  total. All decode; dimensions, metadata, normalized coordinates, box
  extents (rounding tolerance 1e-5), integer IDs and counts pass.
  **Exception to a literal no-empty-label rule:** `BDFD9_0051.webp` and
  `BDFD9_1011.jpg` are intentional training negatives with empty annotations.
  Neither is a broken image. No other unexplained empty labels.
- **PASS — split assertions.** 1,014 author groups; no group, file SHA-256
  or equal perceptual hash crosses splits. Seven cross-split pHash candidates
  at Hamming distance at most four remain in the original split. See the
  [prior visual review](DUPLICATE_REVIEW.md). **CANNOT-VERIFY** physical
  independence of every capture. A hash comparison cannot prove that.
- **PASS — confounding checked, not eliminated.** Metadata has seven
  classes confined to one site *each*. Hole appears at F2, F3 and F4;
  Yarn Dust at F1, F2 and F3. F1–F3 used Pixel 6; F4 used iPhone 14 Pro Max.
  On test F3 contributes only Setup and Hole occurs only at F4.
  Factory AP averages over represented classes; it is not a controlled
  comparison. There are no normal-only test scenes for estimating specificity.
- **PASS — [StitchingNet](results/stitch_audit.json).** Reconstructing
  the label-count partition exactly reproduced [the training split](../ml/datasets/stitchingnet/splits.json).
  Train A/B/C/D/E/H/J: 9,418 crops; validation F/I: 2,566; test G/K:
  2,581. All eleven classes occur in every split. Both thread suffixes
  occur in each split; no cross-fabric file, decoded-RGB or equal-pHash
  link. Filenames give no dependable independent sequence identifier.
  Assignment used counts and duplicate constraints, not predictions.
  Thread and fabric remain associated; only two test fabrics. A random
  frame split risks leakage; no such score is reported.
- **PASS — terms and attribution.** [DataCite BDFD9](https://api.datacite.org/dois/10.17632/z49cc7zvfc.3):
  Nath et al., Mendeley Data v3, CC BY 4.0.
  [DataCite StitchingNet](https://api.datacite.org/dois/10.17632/6tdthsjgfc.1):
  Jung and Kim, v1, CC BY-NC 4.0. The [four-author article](https://doi.org/10.1093/jcde/qwaf037)
  is a distinct work. Installed Ultralytics metadata: AGPL-3.0.
  [Dataset references](DATASETS.md), [notices](../THIRD_PARTY_NOTICES.md)
  and [software license](../LICENSE) apply. No commercial clearance inferred.

## B. Training, checkpoint identity and chronology

`python -B -u -m scripts.verify_inputs --only training` → exit 0.
Per-run `run.json`, `args.yaml` (detector) or `args.json` (classifier),
and epoch CSV are under `docs/results/<run_id>/`. Local checkpoint hashes,
initial weights, validation optima, serialized detector fitness, class
weights, split digest, staged graph and both API report copies matched.

```text
run                         epochs/best   validation score      elapsed seconds
fabric-E1-seed0                150/136    0.45875               5015.561
fabric-E1-seed0-benchmark        1/1      0.00699                183.471
fabric-E1-seed1-restart        143/113    0.44902               4613.294
fabric-E2-seed0                131/101    0.45375               4052.484
fabric-E3-seed0                121/91     0.42320               8954.060
stitch-b0-seed0                 29/23     0.4249773828364209    2211.639
```

- **PASS for completed runs; FAIL for complete records of every attempt.**
  All six above record the RTX 3050 Laptop GPU, seed, wall time and settings.
  Detector metric is validation mAP50–95; classifier metric is macro-F1.
  The original seed-one attempt ends at epoch 48 (1,399.86 trainer seconds);
  seed two ends at 77 (2,451.11). Neither has a completed run record. These
  are not wall times or seed scores. The restarted seed-one validation
  result was not a candidate. No test-based seed comparison, training
  variance estimate or total time including interruptions is justified.
- **PASS — orientation and transfer.** Hash-matched COCO YOLO26s/n and
  ImageNet EfficientNet-B0 initializations, not training from scratch.
  Detector run YAMLs have degrees, shear, perspective, mixup, cutmix and
  copy-paste zero; horizontal and vertical flips 0.5; translation 0.1;
  scale 0.5; HSV 0.01/0.3/0.25; mosaic enabled then closed for the last
  ten epochs of full runs. No axis swap, transpose, quarter turn or custom
  transform in the detector path. Generic classification settings in
  Ultralytics YAML do not enable those transforms for detection. The
  automatic optimizer resolved to AdamW, initial rate 0.000769. Stitch
  head-only then joint AdamW uses train-only inverse frequencies.
- **PASS — detector pre-test freeze.** `git log --reverse --format="%h %cI" -- docs/EXPERIMENT_LOG.md docs/results/fabric_selection.json docs/results/fabric_operating_point.json docs/results/fabric_test_report.json`
  shows `3f83735` at 01:41:47 UTC on 20 December, before report start
  01:42:35 at `0f43cd3`, report committed in `29a2d65`.
  [Selection](results/fabric_selection.json) used seed-zero validation
  mAP50–95 then mAP50, **not** latency. The stripped checkpoint epoch
  field is not the epoch source; the archived CSV and saved fitness are.
- **CANNOT-VERIFY — independent pre-test timestamp for stitch.**
  `git show a71391a:ml/evaluation/evaluate_stitch.py` freezes and logs
  before test inference. The validation quantile rule predates scoring
  (`e9b4b22`). Point start 15:48:08, report start 15:49:58 UTC are
  consistent with local validation and test caches, but
  `git show --stat 7f7884b` first commits training result, point and
  test report together at 15:53:21. This does not establish an independent
  timestamp. No evidence of test-driven model or threshold choice was
  found. Local timestamps are not a guarantee of first access.

## C. Frozen test replay, operating points and uncertainty

```powershell
python -B -u -m scripts.replay_results --predict --id final-review
python -B -u -m scripts.replay_results --score --record --id final-review
```

Use a new `--id` for a new authorized replay and omit `--record` to check
without publishing. The predictor refuses to reuse an existing directory;
scoring checks ordered image hashes and the completed run marker. See
[independent output and added class intervals](results/independent_replay.json).

```text
Validation detector: 220 images, all 99 grid points match. Locked threshold 0.25
Validation stitch: 2566 crops; locked 20th percentile 0.30377269327059253
COCOeval & project match: AP50, AP50:95 0.8554177683657906 0.4705363339791149 TP FP FN 133 44 29 macro P/R/F1 [0.80682 0.85013 0.82485]
NumPy & sklearn match: accuracy 0.29794653235180163 macro P/R/F1 [0.34169 0.32546 0.29924] binary AUROC 0.576797132171725 retained 2370 normal correct 0
```

- **PASS — detector.** Fresh exported ONNX outputs, not the original
  prediction cache. Project `analyze` matched every saved metric,
  subgroup, confusion cell, area bin, error example and curve in the
  [report](results/fabric_test_report.json). Independent pycocotools
  bbox evaluation used a common coordinate scale preserving IoU, all
  areas, 101 recall points, IoU 0.50:0.05:0.95, maxDets 300 and the
  same 0.001 scoring floor. All per-class and mean AP agreed to absolute
  tolerance 1e-12. A separate greedy matcher checked pooled and per-class
  precision/recall/F1 and the full background-augmented matrix. At the
  validation cutoff, pooled F1 is **not** the mean class F1. The UI
  transport floor is 0.10, not the AP cutoff.
- **PASS — classifier.** Direct NumPy counts and scikit-learn match all
  per-class measures and the confusion matrix in the [report](results/stitch_test_report.json).
  Rank-sum AUROC, binned ECE, coverage, retained accuracy and training
  majority baseline also match. No correct top label among 432 Normal
  crops. At the pre-existing fixed **binary** default 0.5, not a tuned
  optimum, the matrix is `[[0,432],[5,2144]]`. AUROC itself uses no
  cutoff. The validation confidence quantile flags uncertainty; the
  primary scores include *all* crops.
- **PASS — bootstrap as specified.** Both scripts use 1,000 whole-image
  draws with replacement (seed 0), percentile endpoints 2.5 and 97.5.
  Detector image multiplicities apply to all its boxes, shared across
  classes; all macro draws were complete. Classifier resamples retain
  the full label set. The audit independently recomputed the latter and
  added class-F1 intervals. No group, site, machine or seed uncertainty
  is measured. Correlated frames can make these intervals too narrow.
- **PASS — detector parity; FAIL — original numerical classifier criterion;
  PASS — classifier decisions.** `python -B -m scripts.parity --record`
  → 30 detector images, 40 one-to-one same-class matches (IoU > 0.9,
  score difference < 0.02); 30 stitch crops, maximum absolute probability
  difference 0.00181151. One fails the original `rtol=1e-4, atol=1e-5`
  (`K_00_036.jpg`). `git diff e9b4b22 b4ec352 -- backend/tests/test_stitch_parity.py`
  shows the later acceptance change after inspection. No argmax, binary
  or uncertainty decision changed in this subset. [Both diagnostics](results/parity.json)
  are retained. This is not numerical identity or population-wide parity.
- **FAIL — legacy RSS methodology; corrected and remeasured.** The
  inherited script was first committed at `71c5c5c` after the old measurement
  recorded `52c2de4` as HEAD. It measured after calls in
  a shared process. `python -B -m scripts.measure_memory --record` now
  uses a separate interpreter per model and Windows lifetime peak working
  set. The [raw profile](results/runtime_memory.json) records inputs,
  loads and every forward time. Sequential ORT CPU, batch one, one thread,
  three cycling validation images, five warmups and thirty timed calls.
  These are local measurements, not a container memory guarantee.
  [Candidate profiling](results/fabric_comparison.json) used five warmups
  and 100 measured validation images. The original test latency fields
  include the first forward and do not measure HTTP. See [HTTP evidence](DEPLOYMENT_EVIDENCE.md).

## D. Reporting

**FAIL at intake.** The draft conflated validation with test selection
criteria, pooled with macro scores, and per-image with grouped uncertainty.
The seed log and memory description were incomplete. See the
[flaw register](FLAW_LOG.md). Do not treat the intake draft, the gallery's
truncated example count, or the app's live display filters as metric sources.
Small test size, site/device confounding, Hole versus DropStitch ambiguity,
stitch domain shift and the absence of whole-garment capability constrain
every demonstration. Release number checks and paper QA are separate gates.

**PASS for the corrected local release.** `python -B -m scripts.check_numbers
--pre-freeze` checks manifest digests, CSV optima, both API histories,
independent AP, pooled and class scores from the matrices, latency samples,
public result blocks, label coverage and the reviewed numeric context outside
those blocks. `pytest backend/tests/test_numbers.py` exercises deliberate
corruption of both matrices and all generated publications. Only numerical
roundoff separated rank-sum and sklearn AUROC. The checker rejects subsequent
changes to the frozen manifest. Its default mode also runs the paper audit.
Static checks supplement, not replace, the browser tests and the independent
ONNX replay. These checks establish consistency, not historical independence.
