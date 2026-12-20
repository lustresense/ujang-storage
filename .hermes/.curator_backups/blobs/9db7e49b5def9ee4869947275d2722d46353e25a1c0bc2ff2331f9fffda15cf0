# Urgent delegated research and metric reconciliation

## Delegating remote work

- Validate the remote target and one working command from the parent environment before delegating. Include the exact host, path, allowed operations, output location, and a timeout in the child brief.
- Prefer direct SSH to the verified Linux/WSL endpoint for Linux reads and database exports. Avoid nested PowerShell → WSL → shell quoting when direct remote SSH already works.
- Delegate only independent tracks (e.g. exhaustive data comparison, visual comparison, rights verification). For time-sensitive work, specify bounded duration and stop conditions; don't let multiple workers repeat setup or the same failed transport.
- If a child returns blocked/truncated, inspect the artifact/log and correct the actual failure once. Completion status alone is not acceptance.

## Exhaustive network comparisons

- Use a bounded thread pool, deterministic page ordering, per-page timeout and error capture, and persistent intermediate outputs when work may be interrupted.
- Compare against read-only target data; for SQLite use `mode=ro` and `PRAGMA query_only=ON`.
- Report expected, fetched, failed, compared, matching, mismatching, and untested counts. A sample result is not a corpus result.

## Visual metric reporting

- Preserve exact sample page IDs, source hashes, renderer/version, output dimensions, background composition, color mode, and whether images were resized or registered.
- Recompute mean/min/max from corrected raw result data after each rerun. Supersede stale reports and per-page examples.
- Low SSIM/large pixel error means the rendered raster differs under that pipeline; it does not alone prove different text, edition, or semantic content. Avoid an equivalence verdict without alignment, semantic checks, and a declared tolerance.

## Output and communication

- Keep canonical target data untouched; save scripts/results/reports in an isolated research/output directory.
- Verify named artifacts exist and match the reported count before relaying results.
- Under urgency, answer status first and keep the user-facing update short: completed, in progress, or blocked, plus the evidence path and material limitation.
- After a corrected rerun, search the final report for superseded metrics and remove/update stale conclusions before indexing or delivery.

## Case-derived examples

- An exhaustive 604-page request is poorly served by sequential HTTP requests with long per-request timeouts. Parallelize downloads conservatively and record each page's fetch outcome.
- A nested Windows SSH command can fail from quoting even when direct WSL SSH works. Test and pass the direct route instead of repeating nested quoting.
- A worker may finish visual comparisons but leave a first-run report inconsistent with corrected `results.json`; recompute summary metrics from raw JSON and rewrite the report.
- A 20-page stratified SSIM sample is still only a sample. Record its exact page IDs and don't generalize to all pages.
