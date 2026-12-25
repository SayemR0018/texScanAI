# Blockers and approval boundaries

## Decisions still owned by the project team

- **Weights are local, not in Git.** The working copy already has both
  exports. Keep a permitted offline backup of `deploy/models/fabric.onnx`
  and `deploy/models/stitch.onnx`. For a new machine, privately supply
  these exact files and run `scripts\run_local.ps1 -Check`. The report
  SHA-256 values are checked at startup. Copying locally takes minutes,
  with no cloud spend. From a new in-project clone the owner can use
  `python -B -m scripts.supply_clone '.cache/clean'` from the original root
  before first launch. No public weight distribution is presumed.
- **Public deployment blocked.** No confirmed API or static origin and
  no authenticated backend provider. A Vercel connection by itself cannot
  host these Python graphs on a static site. Allow roughly 30–60 minutes
  for sign-in, provider configuration and smoke checks, plus any requested
  idle trials. Account pricing and available credits must be checked by
  the owner; cost cannot be guaranteed. No paid compute approved or used.
  Local presentation requires no hosting account.
- **Training is frozen.** No test-driven selection was identified. An
  independent pre-test timestamp for the classifier cannot be recreated.
  Do not finish seed two or change the published classifier based on test
  failures. A prospective validation-only orientation study could compare
  the baseline with label-aware axis swaps, holding the other settings
  constant. Budget roughly 1.5–2 hours per additional local detector run,
  based on the primary run plus validation; no cloud fees, electricity
  extra. This is a proposal only, not evidence. Any new test claim needs
  independently reserved data. Label acquisition, permissions, time and
  cost require a separate study agreement and are not yet estimable.
- **Stitch applicability.** New fabrics, capture sessions and machines
  are needed before a reliability claim. A classifier rerun alone would
  take about 40–60 minutes locally, excluding collection and annotation;
  it would not repair the existing holdout. Strict numerical agreement
  is not established. Do not re-export or calibrate against these test
  failures. See [audit](EVALUATION_REPORT.md).
- **Owner information.** Supply author, affiliation, course and venue
  before submission. Fill the optional official team/course names in
  `frontend/src/project.ts`. Slides, a poster and a video script require
  separate approval.

The local GPU works. Neither training nor evaluation requires cloud access.
The Mendeley direct file endpoint returned a browser challenge, but the
versioned public Download All endpoint worked. Both archives were acquired.

## Modal backend

The installed CLI responds to `modal --version`. Neither a local Modal
configuration nor both token environment variables were present at preflight.
No paid service has been provisioned. In **Git Bash**, from the project root:

```bash
source scripts/env.sh
modal token new --verify
```

Complete sign-in in your browser. The environment script directs the CLI to
the git-ignored project `.modal.toml`. Alternatively provide `MODAL_TOKEN_ID`
and `MODAL_TOKEN_SECRET` via the execution environment. Do not paste credentials
in chat. Confirm which workspace and budget are approved before public deployment.

The fallback Render and Hugging Face credentials were also absent from the
shell. A local Docker executable was not found. The supplied GitHub repository
is now configured as `origin`; its initial README commit is preserved.
Git hosting does not establish a public inference deployment. No public
application URL has been verified.

The supplied source repository is [SayemR0018/texScanAI](https://github.com/SayemR0018/texScanAI).
The local shell also lacks `VERCEL_TOKEN`. A connected cloud account outside
that shell was not used to publish a frontend pointing at localhost.
After local Modal sign-in, follow the [exact deployment and verification
commands](DEPLOYMENT.md). A public backend origin is required for the build.
