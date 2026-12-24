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
| R09 | Reporting | Inherited paper used the wrong tie-break, pooling, elapsed time, seed status and even-sample median and conflated factory and device identity. | `paper/CLAIMS_EVIDENCE.md`, `scripts.check_numbers`, `paper/tests/test_publication.py` | Critical | Corrected in the manuscript, tables and generated PDF; tag pinned | `99b18cb`, `2d5e45b` |
| R10 | Demo | Incomplete label coverage, unenforced held-out membership; old example script falls back to training or absent truth. | `scripts.qualitative_predictions`, manifest and Playwright | Major | Fixed; all classes represented | `2627fe7`, `f3f9b57` |
| R11 | API | Exception handler could expose traceback details to logs; privacy and readiness tests incomplete. | `backend/tests/test_api.py` | Major | Fixed; isolated no-write, no-reload and import checks pass | `2627fe7` |
| R12 | UI | Detector status on stitch page, racing sample fetches, mixed score types and ambiguous factory wording. | `frontend/e2e/fabric.spec.ts`, delayed real HTTP and dashboard checks | Major | Fixed | `f3f9b57` |
| R13 | Reproduction | Git Bash-only setup, ignored models and E2E dependence on private prediction caches. | Two fresh clones, `DEPLOYMENT_EVIDENCE.md` | Major | Offline runtime verified with supplied graphs; fresh CUDA download incomplete | `2627fe7`, `f3f9b57` |
| R14 | Hosting | No confirmed public backend or frontend; source-only static demo cannot serve inference. | `BLOCKERS.md`, `DEPLOYMENT_EVIDENCE.md` | Major | External prerequisite | — |
| R15 | Safeguards | Training from a clone could overwrite detector reports or fail only after classifier training; no Git pre-test guard. | `test_safeguards.py`, `require_pretest_commit` | Critical | Prevented for future training/evaluation; no retroactive change | `2627fe7` |
| R16 | UI | Chart animations captured partial bars, small scores rounded to endpoints, camera action not keyboard accessible. | Reviewed production browser captures, four widths and keyboard flow | Minor | Fixed | `f3f9b57` |
| R17 | Hygiene | No bundled scan or protection for other ONNX paths. | `scripts.check_release`, `test_safeguards.py` | Major | Added signature, exclusion and size checks; not proof of absence | `2627fe7` |
| R18 | References | Draft mixed article and dataset authors, editions and publication details; some records could not be confirmed. | `paper/REFERENCE_CHECK.md`, checked BibTeX digest, citation and BBL tests | Major | Reconciled and cited verified records; removed unresolved entries | `c53282f`, `2d5e45b` |
| R19 | Paper build | Root make target absent, inherited subdirectory command not reproducible and old output could mask missing source. Proofs exposed font substitution and appendix overflow. | `paper/build.py --offline`, extracted ZIP rebuild and `paper/QA_REPORT.md` | Major | Clean source and archive passes; rejects missing fonts, unresolved references and overflow | `2d5e45b` |
