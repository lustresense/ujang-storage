# Monorepo Cross-Project Auditing & Integration Boundaries

Guidelines and lessons learned when integrating multi-component projects (e.g. Can frontend + Dias backend):

## 1. Single Monorepo vs Multi-Repo Clarity
- Before writing isolated client or server code, verify the repository governance target:
  - Is the goal a **unified monorepo** (`frontend/implementation/`, `backend/`, `frontend/admin/`, `weights/`) or separate repositories with HTTP contract coupling?
  - Never assume multi-repo isolation if the project mandate specifies a unified monorepo.

## 2. Collision & Regression Prevention
- When integrating code from another partner or branch (e.g. `MuhammadDias/HITL`), audit existing directory trees in both repositories.
- If a partner repository contains an older/obsolete snapshot of a frontend component (e.g. `frontend/implementation/`), identify it explicitly and guard against overwriting the authoritative latest frontend.
- Preserve all non-implementation governance and academic files (`SOUL.md`, `DECISIONS.md`, `SOURCE_OF_TRUTH.md`, `.agents/rules/`, `academic/`, `docs/`).

## 3. Communication Before Execution
- When given complex or emotional directives with specifications, acknowledge and state the parsed intent ("jawab dulu baru kerjakan") rather than executing multiple long operations silently.
- Ensure any Git branch push matches the integration branch explicitly requested by the Owner (`can` vs feature branch).
