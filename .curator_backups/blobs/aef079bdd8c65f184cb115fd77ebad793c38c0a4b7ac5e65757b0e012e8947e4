# Git-Less Server Workspace Drift & Author Branch Parity

## Symptom
When serving a web project from a remote server directory that is not a git repository (missing `.git`), the frontend may render an unexpected or placeholder landing page instead of the author's real onboarding or interactive experience.

## Root Cause
Autonomous subagents, prior design sprints, or partial manual edits may have modified `app/page.tsx` or deleted key directories (such as `src/components/onboarding/`) without leaving git tracking on the server.

## Remediation Workflow
1. Identify the canonical remote git repository and author branch (e.g. `lustresense/hitl-momo` on branch `can`).
2. Query the remote git tree via `gh api repos/<owner>/<repo>/git/trees/<branch>?recursive=1`.
3. Compare file lists between remote implementation and the local directory.
4. If divergence is found (e.g. missing `onboarding/CameraIntro.tsx`, `TutorialBrochure.tsx`, or altered `page.tsx`), back up local files and pull/restore the authoritative blobs from the author branch.
5. Rebuild (`npm run build`), verify routes (`/` and subroutes) locally with HTTP probes, and re-publish the preview tunnel.
