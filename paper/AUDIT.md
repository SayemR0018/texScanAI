# Evidence used in the paper

The [intake inventory](HANDOVER_AUDIT.md) records what the inherited
documents claimed. It is not the release evidence. The earlier manuscript
and its PDF remain in `04edc77`. The new manuscript uses the results at
[`results-freeze`](https://github.com/SayemR0018/texScanAI/tree/results-freeze),
not a newly trained model. The [independent evaluation](../docs/EVALUATION_REPORT.md)
records the verification commands, actual observations and exceptions.
The [generated claim map](CLAIMS_EVIDENCE.md) is the numeric index.

## What was checked

- **Sources and labels.** `scripts.verify_inputs --only data` checked
  the versioned archives, extracted bytes, labels, image decoding, class
  order, grouping and split counts. In BDFD9 the polygon tree describes
  the same instances as the box tree. Empty annotations are documented
  training negatives. Equal hashes and author groups do not cross the
  split; [near matches](../docs/DUPLICATE_REVIEW.md) remain a caveat.
  StitchingNet uses whole fabric codes, each associated with one thread
  type. Variable frame-index padding is allowed; the audit checked all
  names and did not recover independent sequence IDs.
- **Selection.** `scripts.verify_inputs --only training` linked saved
  weights, validation caches, epoch histories and deployment digests.
  The [comparison](../docs/results/fabric_comparison.json) contains the
  candidates, not the startup benchmark or later validation repeats. The
  [selection](../docs/results/fabric_selection.json) maximizes validation
  mAP across IoU thresholds, breaking ties by validation mAP at the first
  threshold. Latency is descriptive. The [experiment log](../docs/EXPERIMENT_LOG.md)
  includes interrupted attempts. The wall-time sum uses completed records
  only, including the startup trial and completed restart.
- **Chronology.** `3f83735` contains the detector choice and cutoff before
  scoring. The stitch quantile policy was already in code, but `7f7884b`
  first recorded the selected values and score together. The latter is
  consistent with, not independent proof of, a pre-test freeze. No model
  or cutoff was changed during review. The later reporting tag is not a
  substitute for a prospective protocol.
- **Test replay.** `scripts.replay_results` ran the graph binaries on
  the same held-out observations for verification. [COCOeval, independent
  matching and direct classification counts](../docs/results/independent_replay.json)
  agree with the two canonical reports within the documented tolerances.
  The estimates are not new trials. Pooled and macro scores use different
  denominators. The classifier's validation warning threshold is not the
  binary defect rule. Bootstrap draws resample photographs or crops, not
  factories, materials or training seeds.
- **Serving.** [Parity](../docs/results/parity.json) preserves the original
  numerical failure as well as sampled decision agreement. [Isolated
  processes](../docs/results/runtime_memory.json) provide peak working
  sets, warm-up and validation timings. The [HTTP record](../docs/results/local_http.json)
  is a separate loopback experiment. No cloud endpoint, cold start, load
  capacity or commercial suitability is established.

## Interpreting the exhibits

Site and device are associated, not interchangeable. Several factories
share a phone model. Yarn Dust spans multiple test factories, while
test Hole boxes come from only one. Each site score averages over its own
represented classes. The [detector report](../docs/results/fabric_test_report.json)
does not establish a causal factory effect or a false-alarm rate on
normal-only frames.

The [qualitative cases](../docs/results/qualitative_predictions.json)
were selected for explanation, not frequency estimation. A correctly
named but poorly localized Hole can produce a false positive **and** a
miss. There is no observed direct Hole/DropStitch swap at this operating
point. The [classifier report](../docs/results/stitch_test_report.json)
shows failure on every Normal crop despite high binary recall. The
system must not decide whether to accept work.

## What a reader can reproduce

The [build instructions](README.md) require the full Git history, pinned
paper dependencies and local TeX. Recomputing predictions additionally
needs the exact weights and versioned source data. The source ZIP is a
typesetting package only. See [QA](QA_REPORT.md), [contribution limits](NOVELTY.md)
and [open prerequisites](../docs/BLOCKERS.md). A revised model needs
new independently held-out observations.
