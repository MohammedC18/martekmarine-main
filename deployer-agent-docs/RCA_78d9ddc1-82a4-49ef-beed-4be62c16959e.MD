# RCA — Failed Deploy (Martek Marine) — run 78d9ddc1-82a4-49ef-beed-4be62c16959e

## Problem statement
User's production deploy (`user_deploy`, 2026-07-13 13:12 UTC) FAILED at the build step. Asked for the exact failing step, error text, and root cause. User is running a local `yarn build` in parallel to reproduce.

## Failing step + exact error text
- **Step: `build` (build_image / Cloud Build).** All later steps (mongodb_migrate, manage_secrets, deploy, health_check) are marked failed only as downstream fallout of the build abort.
- Exact stored error (from `get_step_status` / run error_message), verbatim:
  ```
  build_image: activity error (type: v3.InitialDeploy.BuildImage ...): cloud build: Cloud Build failed:
  cloud build: build failed:  (type: TerminalCloudBuildFailure, retryable: false):
  cloud build: Cloud Build failed: cloud build: build failed:  (type: wrapError, retryable: true):
  Cloud Build failed: cloud build: build failed:  (type: wrapError, retryable: true):
  cloud build: build failed:  (type: wrapError, retryable: true): cloud build: build failed
  ```
- This is a **generic wrapper error with NO surfaced compiler / yarn / pip line.** No frontend compile error, no `Module not found`, no pip resolution error is present anywhere in the stored failure.
- The detailed Cloud Build log object (`gs://deployer-build-logs-prod/log-35622cab-c732-453d-8289-932673ea1dd4.txt`) **no longer exists** — `get_build_logs` returns `storage: object doesn't exist` (filtered and raw, retried). The run is ~5 weeks old; the per-build log has aged out of the log bucket, so the line-level Cloud Build output is unrecoverable.

## Root cause — transient Cloud Build infrastructure failure, NOT the app's code
Proven by comparing the failed run against the `super_deployer_autofix` run (`dd9d412c-49c0-469d-a6be-7a0cef888e73`) that **succeeded 5 minutes later** (13:17), via two ephemeral sandboxes:

| Input | Failed run 78d9 | Success run dd9d | Match |
|---|---|---|---|
| entire `frontend/src/**` (App.js, pages, lib, ui, constants, index.js) | md5 set | md5 set | **identical** |
| `frontend/package.json` | `1b79d4b4…` | `1b79d4b4…` | identical |
| `frontend/craco.config.js` | `2cd860c2…` | `2cd860c2…` | identical |
| `frontend/tailwind.config.js` | `586d6c0e…` | `586d6c0e…` | identical |
| `backend/requirements.txt` | `7498481a…` | `7498481a…` | identical |
| Dockerfile | `247fe92c…` | `247fe92c…` | identical |
| Dockerfile.cloudbuild | `c3b0dfea…` | `c3b0dfea…` | identical |
| build-frontend-artifacts.sh | `74f81c40…` | `74f81c40…` | identical |
| entrypoint.sh | `9d899459…` | `9d899459…` | identical |
| nginx.conf | `3fac4757…` | `3fac4757…` | identical |

**The exact same bytes that failed the build at 13:12 built successfully at 13:17.** Combined with the generic `retryable: true` wrapper error and the absence of any real compiler/pip output, this is a transient Cloud Build worker/network flake (e.g. a dependency-fetch or registry hiccup), not a source defect. The "autofix" run changed nothing in the source — it was effectively a plain retry.

### Static review of the failed-run frontend (secondary confirmation)
Read all of the failed run's frontend source directly: `App.js` and every imported module (`pages/LoginPage.jsx`, `pages/AuthCallback.jsx`, `pages/MyQuotesPage.jsx`, `lib/http.js`, `lib/auth.jsx`, `constants/testIds/index.js`, `index.js`). All imports resolve to existing files, all `@phosphor-icons/react` icons used (List, X, ArrowRight, GoogleLogo, SignOut, Package, ChatCircleText, etc.) are valid v2 exports, and JSX is balanced. Nothing in the source would fail a compile.

### What I could NOT do
- Could not reproduce the production Cloud Build run end-to-end in the sandbox: `yarn install` of this dependency tree (React 19 + many Radix + framer-motion + recharts) OOM-kills the eph sandbox at its cgroup limit. That sandbox OOM is NOT representative of Cloud Build (far larger machines) and is not evidence about the production failure.
- Could not read the line-level Cloud Build log (expired from GCS, as above).

## Recommendation
- The user's local `yarn build` will almost certainly PASS — the source is provably identical to a build that succeeded in production.
- **No code change is required for this build failure.** The correct action for this class of transient Cloud Build failure is simply to redeploy — which already happened: the autofix run (dd9d412c) and a subsequent run (6131bf38) both succeeded with the same source, so the app did go live.

## Note (separate, unrelated to this build failure)
`describe_deployment_state` currently shows `deployment_status: deleted` with `suspension_reason: negative_credit`. That is a billing suspension, independent of the 13:12 build failure. If the app is currently not serving, that is the reason — the user must settle the negative credit balance to restore it.
