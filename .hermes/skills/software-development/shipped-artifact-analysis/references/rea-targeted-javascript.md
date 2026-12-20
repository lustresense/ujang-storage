# REA targeted JavaScript study

Validated in a study of installed 9Router 0.5.111 with rea-agents 6.8.0. Recheck package help, engines and paths before reuse; these are historical example values, not current deployment facts.

## Working bounded invocation

```python
args = [
    node, rea_script, 'analyze-javascript-application', artifact,
    '--source-path', 'app/custom-server.js',
    '--detail', 'summary', '--evidence_output', new_bundle_path,
    '--format', 'json',
    '--max-semantic-nodes', '1000',
    '--max-semantic-nodes-per-file', '1000',
    '--analysis-timeout-ms', '15000',
]
```

Use actual CLI help first. `--source-path` repeats for exact inventoried relative files, including hidden build directory components; selection does not include implicit dependencies. `--evidence_output` must be new and not overwrite prior evidence. The analysis timeout was per source, not an overall job budget. Capture logs/status outside the artifact. Use explicit supported Node binary and child PATH without changing shell defaults.

Observed successful probes:
- One custom-server file: exit 0, 6.28 seconds.
- Five selected bundles (9489, 5308, 238, 5330, 9100): exit 0, 22.40 seconds; five parsed files, zero parse failures. Semantic limits made coverage partial. 110 findings were not 110 defects.
- Two selected connect/model routes: exit 0, 11.76 seconds; zero parse failures. Routes were `app/.next-cli-build/server/app/api/oauth/[provider]/[action]/route.js` and `app/.next-cli-build/server/app/api/providers/[id]/models/route.js`.

Previous broad runs timed out without evidence; targeted source selection was the tested alternative. Do not keep retrying broad scans or label the analyzer universally broken.

## Evidence interpretation

Summary JSON used `summary.normalized_result`; the complete bundle used `records[0].normalized_result` containing graph, semantic_graph, source_selection and statistics. Inspect schema on the installed version instead of hardcoding permanently. A low-confidence network candidate containing `SELECT ... FROM providerConnections` came from generic `.get()` extraction; direct source context showed SQL, not HTTP.

## Product lesson

The examined 9Router OAuth route created a provider connection with native OAuth results and expiry. The models route selected provider-specific token/accessToken/apiKey according to adapter requirements. This does not require generating an intermediate gateway API key. Internal account authentication, model discovery and model/account routing are distinct responsibilities.

canoPi's requested experience: connect provider accounts in one app, choose models and use them internally. It is not a separate localhost proxy setup. Observed login/preset code was not acceptance evidence of a full internal routing engine. Trace engine capability/auth status before recommending a new router or duplicate token store. Analysis does not authorize implementation.

## Version and reporting discipline

Owner reserves beta promotion. For this product, changelog starts at 0.0.1 and remains 0.0.x until Owner decides otherwise; generic SemVer advice must not override that decision. Keep unrelated dependency and protocol versions untouched. When correcting metadata, preserve dates/content and original line endings; parse JSON/TOML and verify version-only semantic changes. Documentation examples must not relabel an old binary/hash as a newly built artifact. Use a Development label until actual release evidence exists.
