# TexScan AI — final-review handoff

Work on `final-review`, rooted at the local paper checkpoint `04edc77`.
Read [the intake audit](HANDOVER_AUDIT.md). The previous handoff remains
available verbatim via `git show 04edc77:paper/STATUS.md`; its claims are
not current release evidence. All commands below are PowerShell from
`D:\Projects\TexScan AI`. Keep all caches and temporary clones here.

## Phase 1 — orientation (2026-12-24)

- Done: inventoried Git, runtime, ignored data, checkpoints and paper;
  indexed the original claims. Existing paper/PDF is a draft, not a release.
- Verified: full Git blob pass and `scripts.verify_results --committed`
  matched 57 entries from 15 revisions. No test metric has been revalidated
  yet. Seed two lacks completion evidence. Do not resume training.
- Next: `& '.\.venv\Scripts\python.exe' -B -m scripts.verify_results --committed`
  then check source archives, split integrity, frozen checkpoint digests,
  threshold provenance and independent final-only replay.
- Blockers: permission required for long local jobs, retraining or selection
  changes. No verified public app. No tag yet; paper completion follows the
  results freeze. P3 requires explicit approval.
