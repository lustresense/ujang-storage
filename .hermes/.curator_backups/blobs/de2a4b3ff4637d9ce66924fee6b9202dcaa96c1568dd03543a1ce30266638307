# Semantic Quality-Gate Checklist

## Deep-job acceptance

- Exact `request.md` loaded.
- Mandatory sections derived from request and present substantively in report.
- Valid artifacts: `research_round`, `critic`, `gap_analysis` or explicit no-gap decision, `verify`, `synthesis`, `final_review`.
- Claims non-blank and substantive.
- Material claims carry direct evidence links.
- Unsupported claims state a real limitation or reason.
- Sources use canonical/direct `http(s)` URL and at least two meaningful metadata fields. DOI optional.
- URL cannot merely repeat a paper title.
- Synthesis and final review inspect the actual request.
- Quality gate PASS persisted before `DONE`.

## Failure handling

On any failure, persist reasons and use `QUALITY_REJECTED` or `NEEDS_RESEARCH`; do not emit completion notification. Preserve the report and fixture for regression. Legacy `DONE` rows are not valid results until audited by the current gate.

## Required regression paths

1. Historical invalid fixture: reject.
2. Synthetic valid fixture: pass.
3. Change job IDs: verdicts unchanged.
4. Do not run the historical or a new production gesture job during regression.
