# Sequential Multi-Stage E2E Playbook (Kaplay + Next.js App Router)

## 1. Multi-Attempt Object Placement Collision
- **Issue:** In multi-attempt or repeat cycles (e.g. Attempt 2 after failure or revision), game engines retaining creation history will reject placements at identical coordinates via `integratedPlacementAllowed`:
  `!items.some(p => p.id !== ignoreId && p.behavior === "solid" && rectanglesOverlap(rect, p))`
- **Rule:** Subsequent attempts in the same level session MUST use distinct, non-overlapping coordinates (e.g. Attempt 1 at `(180, 70)`, Attempt 2 at `(280, 120)`).

## 2. Multi-Stage Direct URL Navigation
- **Issue:** Multi-stage transitions via UI cards (e.g. clicking `.level-card.nth(2)`) are subject to `entryHold` delays (e.g. 800ms animation hold), canvas exit button state, and race conditions.
- **Rule:** Use direct route navigation in Playwright:
  `await page.goto(BASE + "/levelN", { timeout: 15000, waitUntil: "domcontentloaded" });`
  This mounts the target level canvas instantly and cleanly.

## 3. Engine Teardown Null-Safety
- **Issue:** Telemetry functions reading temporary objects during unmount or transition can crash with `TypeError: Cannot read properties of null (reading 'x')`.
- **Rule:** Always guard transient references:
  `if (destroyed) return; const pa = pendingArt; objectX: pa ? String(pa.pos.x) : "0"`

## 4. Milestone Branching Discipline
- **Rule:** For this user, remote branches on GitHub represent milestone progress snapshots, NOT single branches to overwrite.
- When reaching a verified test pass milestone, create a new branch:
  `git checkout -b feat/gameplay-first-e2e-verified && git push -u origin feat/gameplay-first-e2e-verified`
