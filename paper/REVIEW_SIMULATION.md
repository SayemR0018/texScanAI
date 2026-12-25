# Simulated peer review and author responses

This is an internal critique of the manuscript, not independent external
review or a publication decision. The [claim map](CLAIMS_EVIDENCE.md) and
[evaluation record](../docs/EVALUATION_REPORT.md) are the evidence base.

## Methodology reviewer — major reservations about transfer

**What population does the detector test represent?** Most labels are
associated with one factory each. The group audit can exclude specified
duplicate links, not background shortcuts. A different class mix changes
the denominator of site-level mAP. No test scene is entirely negative.

**Revision:** the dataset, results and limitations sections now describe
the actual shared devices, the labels included at each site and the lack
of a negative-scene false-alarm estimate. We removed the assertion that
factories correspond one-to-one with devices. Small-area recall now
appears beside support, not as a general localization limit.

**Are the intervals and selection defensible?** Whole-image resampling
is reasonable for correlated boxes within photographs, but neighboring
crops may be related. The held-out materials are too few to estimate
between-material variance. A later Git tag cannot prove when the stitch
threshold was chosen. Rechecking an existing test set is not replication
on independent subjects.

**Revision:** report single-model, marginal image intervals; distinguish
the completed validation restart from interrupted runs. State the
detector tie-break, pooled versus macro averaging, validation uncertainty
quantile, fixed binary rule and the unresolved chronology. Disclose
reporting replay and post-test parity criteria. More training, new
materials and adjudicated labels are outside this review.

## Novelty and related-work reviewer — contribution is empirical

**What is new if the backbones, split controls and bootstrap are known?**
No architecture contribution is demonstrated. Comparing against published
scores from other tasks or acquisition regimes would mislead. No
random-frame or augmentation control was run.

**Revision:** the introduction restricts the contribution to the audited
protocol, site and error analysis and the measured local system.
Related work distinguishes masks, boxes, normal-only training and
whole-crop labels, and describes dataset reuse conditions separately from
software licensing. The [reading log](REFERENCE_CHECK.md) identifies the
edition and depth of each check. The orientation comparison is a proposed
experiment, not evidence of improvement.

**Is the annotation caveat being used to excuse errors?** The confusion
matrix does not show direct swaps between Hole and DropStitch. A large
box of the correct category can still fail matching.

**Revision:** the discussion computes overlap from the example coordinates
and explains why the same defect can count as both an extra and a miss.
It treats annotation disagreement and shortcut use as hypotheses. The
stitch failure is explicit in the abstract and the discussion contrasts
binary recall with Normal recall, not with another paper's accuracy.

## Clarity and reproducibility reviewer — evidence must survive a clone

**Can a reader tell which latency, graph and operating point were used?**
The old draft mixed benchmark scopes and relied on a stale PDF. A static
repository does not supply the model binaries.

**Revision:** validation profiles, original forward times, repeated
requests and fresh local processes are reported separately. Actual app
captures and selected successes and failures are labeled. The appendix
gives artifact checks, reporting commands and requirements for inference.
The pinned build renders the paper without model files and recompiles
the extracted archive. See [QA](QA_REPORT.md).

**Residual limitations:** the class matrix is dense in print. Use the
vector original and full-size screenshots when projecting. There is no
external serving test, independently timestamped stitch decision, new
site or new-machine study. Submitting authors must verify attribution,
permissions, disclosure and the target venue's page rules. The current
evidence supports a research demonstration, not a deployment claim.
