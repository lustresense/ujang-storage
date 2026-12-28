# Shipped JavaScript analysis for design transfer

Use a real analyzer run, not tool setup as a substitute for the user's goal. Compare verified mechanisms with the receiving application's actual code boundaries; no implementation or release promotion is implied.

## Bounded REA method verified in this review

1. Record installed target version. Build an allowlisted code-only copy and hash manifest. Exclude runtime data, credentials, user config and node_modules. Never bootstrap the target.
2. Pin REA and inspect its actual engine requirements/help. Keep dependency/runtime acquisition within the approved directory. Invoke an absolute Node executable with per-process PATH; do not repair unrelated shell/npm configuration.
3. Start with one exact file, then selected bundles. Example CLI pattern verified with REA 6.8.0:

```sh
"$NODE" "$REA_CLI" analyze-javascript-application "$ARTIFACT" \
  --source-path app/custom-server.js \
  --detail summary --evidence_output "$NEW_OUTPUT/bundle.json" \
  --format json --max-semantic-nodes 1000 \
  --max-semantic-nodes-per-file 1000 --analysis-timeout-ms 15000
```

For several files repeat `--source-path`; selected sources have no implicit dependency expansion. Use a fresh output path because evidence output does not overwrite. Save argv, stdout, stderr, elapsed time and exit code. Check current CLI help before reusing version-specific flags.

4. Following a timeout inspect surviving process/output state, then change scope or bounds. Do not duplicate unchanged work or label the target unsupported from timeout alone. A single-file run and a five-bundle run completed successfully after broad runs had timed out.
5. Parse both summary and retained evidence. Successful exit does not mean complete graph coverage. Preserve unselected-file counts, limited examination, truncated semantic coverage and explicit unknowns.
6. Check graph candidates against source. In a bundled gateway, generic `.get()` extraction labeled SQL SELECT strings as low-confidence network endpoint candidates. Those are not verified HTTP endpoints. Finding counts are observations, not bug counts.

## Mechanism comparison checklist

- Separate provider identity, account/connection, model and combo scheduling.
- Distinguish session-sticky model choice from account rotation.
- Inspect request-scoped rejection versus account cooldown/backoff and retry eligibility.
- Locate credential refresh ownership without opening credential stores.
- Trace streaming fragment buffering, protocol/tool-call normalization, termination, cancellation and usage.
- Compare a receiving app's UI preset/login RPC with its actual engine behavior. A Smart Router label alone proves no routing implementation.
- Present adaptation proposals separately from current capabilities and runtime acceptance.

## Orchestration contract

Announce every delegation with purpose and write permissions. One mutator per resource. Brief host/path, exact known evidence, bounded acceptance and edit-first sequence. Avoid repeated broad audits when a worker needs only a small correction. Clone, installation, execution, verified findings and applied implementation are distinct report states.
