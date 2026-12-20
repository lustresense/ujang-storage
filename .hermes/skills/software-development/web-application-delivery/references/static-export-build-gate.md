# Static Export Build Gate & Verification

In static exports (Next.js `output: 'export'`), code edits (`.tsx`, `.css`) do NOT affect the running app until `npm run build` regenerates the export directory (`out/`).

- Never declare a UI/route fix complete before running `npm run build` and verifying exit code 0.
- Prematurely declaring completion causes the user to test stale, unbuilt bundles.
- Always execute: Edit -> `npm run build` -> restart server -> test live endpoint -> report.
