# Monorepo In-Repo Governance & Automated Versioning Rules

Guidelines and protocols for operating inside an official shared monorepo with multiple project owners and automated repository governance.

## 1. Mandatory In-Repo Governance (AGENTS.md)
- When a repository adopts an official monorepo architecture, `AGENTS.md` (at repo root) and subproject routers (such as `contexts/<owner>/AGENTS.md`) become the primary repository law.
- Every agent and contributor is required to read `AGENTS.md` during cold start alongside `README.md` and `NOW`.
- Explicitly note this requirement in global tracking files:
  - `INDEX.md`: In the project registry table and authority conflict notes.
  - `NOW/<id>.md`: At the top under a dedicated section `## Aturan Repositori & Monorepo (Wajib Baca)`.

## 2. Ownership Boundaries & Subproject Isolation
- Monorepos often partition responsibilities between owners (e.g., `frontend/implementation/` for user-facing gameplay/NUI, vs `backend/` and `frontend/admin/` for inference, data, and administration).
- Never modify files owned by another team or unilaterally alter shared API contracts (`contracts/`) without verified cross-owner review.
- Never assume changes in one subproject allow bypassing global repository standards.

## 3. Automated Versioning Protocols (Anti-Manual Edits)
- Never manually edit version strings in individual subproject files (e.g., editing only `frontend/implementation/package.json`).
- If the monorepo provides a centralized versioning script (e.g., `python3 scripts/bump_version.py`):
  1. Always run the script with proper arguments (`--type`, `--bump`, `--source`, `--evidence`, `--change`).
  2. The script must synchronously bump `VERSION`, all subproject manifest files (`package.json`, `main.py`), and write the changelog entry at the top of `CHANGELOG.md`.
  3. Verify with `--check` (e.g., `python3 scripts/bump_version.py --check`) to ensure all versions agree before committing.
  4. Include the assigned version tag in the commit subject: `type(scope): description (MAJOR.MINOR.PATCH-alpha)`.
