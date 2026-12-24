# Simulated peer review (three reviewers)

## Reviewer 1 — methodology
- "Single seed per test evaluation; seed repeats are validation-only. Weak."
  Response: stated plainly (single run; repeats documented); test evaluated
  once by design — multi-seed test repeats would violate the protocol.
  ACCEPTED AS LIMITATION, disclosed.
- "142-image test set; per-class CIs span 0.3+ for some classes."
  Response: CIs reported everywhere; class rankings not over-claimed.
- "Bootstrap resamples images, but correlated same-group images may inflate
  tightness." Group-aware bootstrap not implemented — disclosed as
  limitation (groups were already constrained to one split side).
- "No ablations for the orientation constraint or grouped split."
  Response: explicitly framed as design decisions + future work, not
  measured effects. Verdict: fair but fixable only by new training runs;
  listed as future work with concrete protocol.
- "Why E1 over E2 when E2 is cheaper and nearly equal?" — answered in
  analysis (pre-registered criterion) but arguably arbitrary. Disclosed.

## Reviewer 2 — novelty / related work
- "No novel architecture; contribution is a pipeline + honest analysis."
  Valid — the paper's contribution list is restricted to evidence-backed
  items (leakage control, confounding quantification, negative result,
  serving path). No SOTA claimed anywhere.
- "Grouped cross-validation and leakage awareness are standard practice."
  True — phrased as 'we show/quantify', not 'we invent'. The specific
  quantifications (class↔factory↔device exact correspondence;
  Normal-collapse under fabric holdout) are dataset-specific findings.
- "Prior stitch work (Jung et al. F1=0.99) not numerically compared."
  By design — different split/protocol; comparison would be misleading.
  Explained in analysis.

## Reviewer 3 — clarity / reproducibility
- Fig 1/2 diagrams are functional but plain.
- Tables are generated from artifacts; macros prevent transcription
  errors — a strength worth noting to real reviewers.
- `paper/AUDIT.md`, `CLAIMS_EVIDENCE.md`, `REFERENCE_CHECK.md` exceed
  typical repro attachments. `make paper` regenerates.
- Remaining readability debts: stitch per-class table is dense; Fig 6
  labels small but legible at 100%.

## Likely rejection reasons (and status)
1. "Small applied project on public datasets" — inherent; mitigated by
   honest framing, cannot be fixed by editing.
2. "Single-seed test results" — disclosed; fixable only by more training
   (seed2 validation replay running; test repeats stay prohibited).
3. "No deployed system evidence" — local serving verified; cloud deploy
   blocked (documented in LIMITATIONS, not hidden).
4. "Classifier performance is poor" — presented as the negative result it
   is; this is a finding, not a defect of the paper.

## Fixes applied after this review
- Hole FP count corrected to computed 6/12 (was drafted 8/12).
- All prose numbers replaced by generated macros.
- Factory table redesigned (wrapped p{} column) to remove overfull.
- RT-DETR, Ishakian, Hendrycks identifiers corrected during verification.
