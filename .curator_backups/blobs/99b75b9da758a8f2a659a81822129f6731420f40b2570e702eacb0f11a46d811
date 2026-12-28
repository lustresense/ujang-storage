# Academic Claim Gate

Audit all audience-facing labels, cards, charts, tables, logs, and generated reports before a bimbingan or sidang demo.

## Classification matrix

| Classification | Minimum evidence | Safe wording |
|---|---|---|
| VERIFIED ENGINEERING | Fresh command output or current browser result | “80 automated tests passed in the current build.” |
| SYNTHETIC TEST | Test fixture/hook plus test artifact | “MediaPipe interaction was exercised with synthetic landmarks.” |
| DEMO / SEED DATA | Explicitly coded fixtures or local seed store | “Illustrative dashboard data; not an empirical result.” |
| HUMAN QA REQUIRED | Needs webcam, lighting, physical input, or manual user observation | “Physical webcam validation remains pending.” |
| EMPIRICAL RESULT | Dataset/sample definition, method, raw/result artifact, timestamp, reproducible analysis | “Top-3 accuracy was X on dataset Y under procedure Z.” |
| PROPOSED / PLANNED | Proposal or roadmap only | “Planned integration” or “target metric,” never “implemented.” |

## Red-flag claims

Treat these as unsupported until traced to evidence:

- Completion percentages.
- Accuracy, latency, FPS, jitter, override rates, or confidence values.
- Dataset and participant counts.
- “Camera available,” “live,” “real-time,” or “healthy” status.
- Claims that a supervisor reviewed or approved an experiment.
- Claims of student behavior, learning impact, automation-bias reduction, or user satisfaction.
- Backend/database/API persistence when the implementation is LocalStorage, mock adapter, or seed state.
- “Partner classifier integrated” when the app still uses a mock prediction provider.

## Audit procedure

1. Search source and generated output for metrics, percentages, `mock`, `seed`, `live`, `camera`, `verified`, `completed`, and named reviewers.
2. Trace every result-like value to a current evidence artifact.
3. If no artifact exists, remove it or label it `DEMO / SEED`.
4. Separate proposal intent from current implementation.
5. Separate historical verification totals from fresh totals; rerun the current suite.
6. Check generated Markdown/PDF/report functions too—misleading seed data can leak through exports even when the overview is corrected.

## Proposal alignment

A proposal proves that a feature is intended, not that it is implemented or validated. Present progress in three columns:

| Proposal element | Current implementation evidence | Remaining validation |
|---|---|---|
| Finger tracking input | Source integration + synthetic test | Physical webcam/lighting QA |
| Top-3 prediction UI | UI flow + mock-provider test | Partner classifier integration and real metric evaluation |
| HITL decisions | Accept/Correct/Override/Redraw flow tests | Student usability study |
| Gameplay consequences | KAPLAY branches and browser evidence | Target-user evaluation |
| Interaction logs/dashboard | Local prototype/store tests | Partner backend, database, and analysis pipeline |

## Presentation wording

Prefer:

- “Prototype flow implemented and automated tests pass.”
- “Prediction values shown in the demo are deterministic fixtures.”
- “Physical-camera testing and student study are the next validation stage.”

Avoid:

- “The AI is 96.8% accurate” without empirical evidence.
- “MediaPipe works in real time” when only synthetic injection was tested.
- “The system is 88% complete” without an accepted measurement model.
- “The dashboard tracks research results” when it displays seed values.
