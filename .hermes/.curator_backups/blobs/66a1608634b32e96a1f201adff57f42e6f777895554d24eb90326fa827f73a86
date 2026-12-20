# Research Controller Runtime Architecture & QX-Labs Vendor Audit

## 1. Factual Audit: Usage of qx-labs/agents-deep-research
Although `/home/agentops/research-controller/vendor/agents-deep-research` exists as a git clone of `https://github.com/qx-labs/agents-deep-research.git`, it is **completely inactive**:
- **0% upstream invocation**: `IterativeResearcher` and `DeepResearcher` are never imported, instantiated, or executed anywhere in `app/` or `tests/`.
- **Package absent from venv**: `import deep_researcher` raises `ModuleNotFoundError`.
- **Sub-agents uncalled**: `KnowledgeGapAgent`, `ToolSelectorAgent`, and `ObservationsAgent` execute 0 times.
- **Upstream iteration loops**: 0.

## 2. In-House Architecture Components (100% Custom in `app/`)
- **Controller & State Machine (`app/controller.py`)**: SQLite-backed transactional state machine in `research.db`. Owns web crawling, LLM worker execution, task persistence (`task_results`), and evidence provenance (`sources`, `claims`, `evidence_links`).
- **Planner (`app/planner.py`)**: Custom planner parsing `request.md` into subquestions and mandatory semantic sections.
- **Search & Scraper Adapter (`app/search_adapter.py`)**: Host-side multi-provider search (Tavily, Exa, Serper, Parallel) and direct page fetching with trafilatura/BeautifulSoup. Workers never receive tool handles.
- **Critic & Gap Analysis (`app/critic.py`)**: Evaluates evidence coverage and dynamically enqueues targeted gap tasks for subsequent research rounds.
- **Synthesizer (`app/synthesizer.py`)**: Projects claims, evidence links, and canonical source metadata into multi-format deliverables (`report.json`, `final_report.md`, CSVs, JSONLs, specs).
- **Semantic Quality Gate (`app/quality_gate.py`)**: Validates canonical URLs, direct evidence links for verified claims, substantive limitations for unsupported claims, and presence of all mandatory semantic sections.

## 3. Actual Runtime Call Graph
```text
[Input: request.md]
       │
       ▼
[Inbound API / CLI] ──► app/runtime.py / app/cli.py
       │
       ▼
[app/controller.py: create_job()]
       │ (Persist request.md, initialize SQLite job row, status: PLANNING)
       ▼
[app/controller.py: run_job()]
       │
       ├─► [app/planner.py: create_plan()]
       │         │ (Decompose request.md via orchestrator model)
       │         ▼
       │   (Write plan.json, insert tasks sq_1..sq_N, status: RESEARCHING)
       │
       ├─► [Worker Loop: app/controller.py: _execute_task()]
       │         │
       │         ├─► [app/search_adapter.py: search()] (Tavily / Serper / Exa)
       │         ├─► [app/search_adapter.py: fetch_page_content()] (Scrape page body)
       │         ├─► [app/llm_adapters.py: call_worker()] (LLM extracts findings/claims)
       │         ├─► [app/controller.py: _persist_output()] (Save to task_results)
       │         └─► [app/controller.py: _materialize_and_complete()] (Upsert sources & claims)
       │
       ├─► [app/critic.py: evaluate_round()]
       │         │
       │         ├─► Gap detected ──► Enqueue gap_r<N>_* tasks ──► status: NEEDS_RESEARCH / GAP_FILLING (Loop)
       │         └─► No gap / Max rounds ──► Proceed to Synthesis
       │
       ├─► [app/synthesizer.py: write_report()]
       │         │ (Fetch claims, sources, evidence_links from SQLite)
       │         ▼
       │   (Generate report.json, final_report.md, evidence_matrix.csv, claims.jsonl, sources.jsonl, specs)
       │
       └─► [app/quality_gate.py: validate_job_directory()]
                 │
                 ├─► PASS ──► [app/controller.py: _finish_job()] ──► status: DONE
                 └─► FAIL ──► status: QUALITY_REJECTED / NEEDS_RESEARCH
```
