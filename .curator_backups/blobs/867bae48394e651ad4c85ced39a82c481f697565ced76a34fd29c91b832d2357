# Synthesizer Evidence Projection & Quality Gate Deliverables

## 1. Projecting Evidence Links to Claims
Raw database selects on `claims` table do not automatically carry the canonical source URL.
When assembling `report.json`:
- Query `evidence_links` joined with `sources` on `source_id`.
- For any claim whose status is `VERIFIED` or `SUPPORTED`, map the associated `url` onto `claim["evidence_link"]`.
- If a claim has no valid `evidence_link`, explicitly mark it `status = "UNSUPPORTED"` and provide a substantive `limitations` explanation (>= 12 characters).

## 2. Source Normalization and Filtering
Web search snippets and raw LLM extraction can introduce bibliographic records that lack valid `http(s)://` or DOI links:
- Filter the final `sources` list in the report so that every included source has a canonical `url` starting with `http` or a valid `doi`, and carries sufficient metadata (count of title, authors, year, venue, summary >= 2).
- Drop unverified title-only stubs.

## 3. Mandatory Deliverable Artifacts
A complete deep research output requires multi-format exports:
- `report.json`: must include substantive text under each required semantic section key (`candidate interaction table`, `exact physical motion`, `detection hypothesis`, `state-machine placement`, `conflict analysis and alternatives`, `evidence strength`, `prototype test plan`, `open questions`).
- `final_report.md`: Markdown synthesis with inline source references.
- `sources.jsonl`, `sources.csv`
- `claims.jsonl`
- `evidence_links.jsonl`, `evidence_matrix.csv`
- `gesture_motion_spec.md`
- `critic_round_01.md`, `critic_round_02.md`, etc.
- `research_execution_log.md`

## 4. Pending Task Draining at Max Rounds
When checking if a job has reached `max_rounds`:
- Never terminate immediately if `_next_task(job_id)` still returns pending gap tasks for that round.
- Allow the final round's tasks to finish and evaluate the quality gate before setting terminal status.
