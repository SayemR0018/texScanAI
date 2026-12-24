# Review register

Critical = invalidates results or misleads; Major = breaks a core feature
or damages credibility; Minor = polish. “Disclosed” is not a claim that a
historical event or model limitation was repaired. Fix revisions identify
the implementation, not necessarily the later evidence commit.

| ID | Area | Description | Evidence / regression check | Severity | Status | Fix commit |
|---|---|---|---|---|---|---|
| R01 | Provenance | Prior paper handoff absent from main; stale draft could be mistaken for release. | `git log paper`, `paper/HANDOVER_AUDIT.md` | Major | Recovered with lineage | `2b780cb` |
| R02 | ML | Old audit could rewrite derived YAML and did not fail on wrong official totals or out-of-frame boxes. | `scripts.verify_inputs --only data`, `test_release_audit.py` | Critical | Fixed | `0b2bbd3` |
| R03 | ML | Existing evaluation entry points return saved reports; this does not independently verify metrics. | `scripts.replay_results`, `independent_replay.json` | Critical | Fixed; no score correction needed | `0b2bbd3` |
| R04 | Validity | Normal recall is zero on unseen stitch fabrics; confidence is not a reliable accept/reject rule. | Stitch matrix and binary counts in replay | Critical | Disclosed; new data/holdout required before an improved claim | No model change |
| R05 | Chronology | Stitch policy predates test but actual decision and score first committed together; completion headings reuse launch times. | `git show --stat 7f7884b`, evaluation report §B | Major | Historical timestamp cannot be recovered; disclosed | See report |
| R06 | Replication | Seed-one restart omitted from draft; original attempt and seed two incomplete. | `scripts.verify_inputs --only training`, experiment log | Major | Documented, not resumed | `0b2bbd3` |
| R07 | Parity | Stitch tolerance changed after observing test outputs. Original numerical criterion still fails one crop. | `scripts.parity`, `parity.json`, `git diff e9b4b22 b4ec352` | Major | Both criteria now reported; no equivalence claim | `0b2bbd3` |
| R08 | Benchmark | RSS script shared a process, sampled after calls and claimed isolated peaks; generator uncommitted when originally run. | `scripts.measure_memory`, raw `runtime_memory.json` | Major | Remeasured with child processes and OS high-water counters | `0b2bbd3` |
| R09 | Reporting | Inherited paper uses wrong tie-break, pooling, elapsed time, seed status and even-sample median; prose not provenance-checked. | `paper/HANDOVER_AUDIT.md`, `docs/EVALUATION_REPORT.md` | Critical | Open; draft quarantined | — |
| R10 | Demo | Incomplete label coverage, unenforced held-out membership; old example script falls back to training or absent truth. | `scripts/qualitative_predictions.py` at intake | Major | Open | — |
| R11 | API | Exception handler can expose traceback details to logs; privacy and readiness tests incomplete. | `backend/app/main.py` at intake | Major | Open | — |
| R12 | UI | Detector status on stitch page, racing sample fetches, mixed score types and ambiguous factory wording. | `frontend/src/main.tsx`, `records.tsx` at intake | Major | Open | — |
| R13 | Reproduction | Git Bash-only setup, ignored models and E2E dependence on private prediction caches. | README, `frontend/e2e/fabric.spec.ts` at intake | Major | Open | — |
| R14 | Hosting | No confirmed public backend or frontend; source-only static demo cannot serve inference. | `BLOCKERS.md`, `DEPLOYMENT_EVIDENCE.md` | Major | External prerequisite | — |
