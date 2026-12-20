# Deployment prerequisites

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
