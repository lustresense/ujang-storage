---
name: project-documentation
description: Maintain CHANGELOG.md, PRD, SPEC.md with Keep a Changelog.
---

# Project Documentation Standards

## WHEN TO USE
- Initializing a new project repo (add CHANGELOG.md immediately)
- Auditing existing projects for missing documentation
- Creating/updating PRD or SPEC.md after spec changes
- Ensuring consistency across a portfolio of projects

## CHANGELOG.md (Mandatory for Every Project)

### Format: Keep a Changelog + SemVer
```markdown
# Changelog
All notable changes to [Project Name] will be documented in this file.
The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]
### Added
### Changed
### Deprecated
### Removed
### Fixed
### Security

## [X.Y.Z] - YYYY-MM-DD
### Added
### Changed
...
```

### Required Sections per Release
| Section | When to Use |
|---------|-------------|
| `Added` | New features, files, capabilities |
| `Changed` | Changes in existing functionality |
| `Deprecated` | Soon-to-be removed features |
| `Removed` | Removed features |
| `Fixed` | Bug fixes |
| `Security` | Vulnerability fixes |

### Versioning Rules
- **Patch (Z)**: Bug fixes, docs, minor tweaks
- **Minor (Y)**: New features, backward-compatible
- **Major (X)**: Breaking changes, architecture shifts
- **Unreleased**: Accumulate changes until next release

### Git Integration
- Add `CHANGELOG.md` in initial commit
- Update `## [Unreleased]` section with each feature/fix commit
- On release: move `Unreleased` content to new version section, tag `vX.Y.Z`
- Commit message: `docs: release vX.Y.Z` + changelog update

## PRD / SPEC.md (Spec vs Reality)

### When to Create
- New project kickoff (PRD v1.0)
- Major pivot or architecture change (PRD v2.0+)
- After reality check: spec ≠ implementation

### Structure
```markdown
# PRD: [Project Name] — v[version] ([date])

## 1. Product Identity
## 2. Target Market & Packages
## 3. User Flows (Ringkas)
## 4. Tech Stack — SPEC vs REALITY (table)
## 5. Architecture Target (Phase 1 → 2)
## 6. Immediate Action Items (Priority Order: P0/P1/P2/P3)
## 7. Data Model (Core Entities)
## 8. API Contract (Minimal)
## 9. Visual System (Design Tokens)
## 10. Definition of Done (Per Feature)
## 11. Open Questions (Owner Decide)
## 12. Changelog
```

### Spec vs Reality Table (Critical)
| Layer | Spec (Target) | Current Implementation | Gap | Decision |
|-------|---------------|------------------------|-----|----------|

Decisions: `Keep` | `Migrate` | `Defer` | `Rewrite`

## Project Docs Folders
- Every repo: `docs/plan/` (rencana + spesifikasi revisi) and `docs/report/` (findings, audit, QA, eksekusi nyata).
- Plan filenames tied to version: `plan-v<from>-to-v<target>-<goal>.md`, never date-only. Full rule: `project-context-management` §2b.
- Plans never stored in `~/.hermes/cache/` or `.hermes/plans/`.

## Multi-Project Audit Checklist
Run periodically across all projects in `/home/user_06/projects/`:
- [ ] Each project has `CHANGELOG.md` at repo root
- [ ] Each project has git repo initialized
- [ ] CHANGELOG follows Keep a Changelog format
- [ ] Version tags match CHANGELOG entries
- [ ] PRD/SPEC.md exists for active projects
- [ ] Spec vs Reality table is current
- [ ] `docs/plan/` and `docs/report/` exist; no date-only plan filenames

## Pitfalls
- ❌ Creating CHANGELOG only after first release (do it at `git init`)
- ❌ Mixing "internal dev notes" with user-facing changelog
- ❌ Skipping Spec vs Reality table → drift goes unnoticed
- ❌ Using different formats across projects
- ❌ Forgetting to push CHANGELOG to remote

## References
- `references/changelog-template.md` — starter template
- `references/prd-template.md` — PRD structure with Spec vs Reality table
- `references/spec-vs-reality-example.md` — filled example from Moments v2.0