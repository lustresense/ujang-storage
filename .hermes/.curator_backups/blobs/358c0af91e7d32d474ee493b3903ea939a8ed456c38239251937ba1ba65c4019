# Owner push-policy & execution rules (WSL release work)

Learned 2026-12-17 during Sketchbook dev sync. Applies to any WSL→dev release work for this Owner.

## Push policy: local-first, GitHub-last
- "Sambungin ke dev", "cobain di dev", or "push ke lokal" means:
  1. build the served checkout,
  2. sync/refresh dev so the Owner can check it visually,
  3. commit locally on the WSL branch (`git commit`).
- Push to GitHub (`git push origin ...`) happens ONLY when the Owner explicitly says "push ke github" or names a remote.
- Never treat "push ke lokal / sambungin dev" as license to push origin. The Origin remote (`github.com/lustresense/hitl-momo.git`) must not receive the branch unless asked.

## Execute, don't ask
- When the instruction is clear ("kerjain", "sambungin", "testing baru commit"), pick the safest path and run it end-to-end.
- Do NOT open `clarify()` loops restating an already-clear request. The Owner escalates hard when asked to re-confirm obvious intent: "gausah nanya2 ... kerjain ... solve sendiri yang paling aman".
- One terse "gw baca sebagai X, gas" line is enough; then execute.

## Verify visually for the Owner
- After syncing dev, capture screenshots of the public URL and attach via MEDIA — the Owner checks visuals himself.
- Playwright screenshots taken INSIDE WSL land on the WSL filesystem and cannot be attached to Telegram from the VM. Take them with the VM's own headless Chromium instead: see `references/vm-headless-chromium-screenshots.md`.

## Separate your changes from pre-existing failures
- Before claiming tests pass/fail, diff failing files against branch HEAD:
  - `git diff --quiet HEAD -- <test-file>` → SAME means untouched,
  - `git diff --stat HEAD -- src/` → 0 lines = no source changes from you.
- Files `SAME` vs HEAD with 0 `src/` diff = pre-existing failures, NOT regressions from your edits.
- Report pass/fail counts + this evidence, instead of saying "all tests fail".

## Respect repo author convention
- Commit with a one-shot identity override so the required author appears without editing config:
  `git -c user.name='Deano' -c user.email='lustresense@gmail.com' commit ...`
- Repo-local `git config user.name` may hold a different user (Sketchbook had `MuhammadDias`); do not rely on it, do not change it.
