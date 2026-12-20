---
name: project-context-management
description: Use on project switch or start. Manage INDEX/NOW/CHANGELOG.
version: 1.2.0
author: Ujang
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [project-context, session-continuity, documentation, versioning]
    related_skills: [project-documentation, parsing-optimize, plan]
---

# Project Context Management

**Class-level skill** for maintaining project continuity across Hermes sessions using native file-based context (INDEX, NOW, CHANGELOG, plus per-project `docs/plan/` and `docs/report/`) instead of volatile memory or external systems.

---

## WHEN TO USE

- Starting a new session on a known project
- Switching between projects mid-session
- User asks "where did we leave off on X?" or "lanjut [project]"
- Any project change that needs documentation update
- Setting up project context discipline for a new project
- Revising an existing plan, or recording audit/finding results

---

## CORE PRINCIPLES

### 1. Three-File Discipline + Project Docs (Mandatory)

| File | Purpose | Versioning | Update Trigger |
|------|---------|------------|----------------|
| `INDEX.md` | Global locator: project IDs, paths, access methods | Never (only when pointers change) | New project, path change, access method change |
| `NOW/<id>.md` | Operational checkpoint: current focus, blockers, next action | **NONE** — in-place overwrite only | Milestone done, blocker found/fixed, focus change |
| `CHANGELOG.md` (project repo) | Versioned history (Keep a Changelog, newest-first) | **YES** — cumulative `0.0.x` from `0.0.1` | Every user-visible change, feature, fix, doc |

**NEVER** version `NOW` files. They are snapshots, not logs.

### 2. Project Docs Folders (in repo) — WAJIB

Setiap project repository WAJIB memiliki:
```
<project_root>/docs/plan/      # rencana + spesifikasi revisi (satu live doc per version series)
<project_root>/docs/report/    # laporan temuan, audit, QA, hasil eksekusi nyata
```
- Jika belum ada: `mkdir -p docs/plan docs/report` + `.gitkeep` agar terlacak git. Tidak menghapus isi existing.
- Semua perencanaan dan revisi HARUS tersimpan di repo project.

| Path | Isi | Aturan |
|------|-----|--------|
| `docs/plan/` | Rencana **dan** spesifikasi revisi (satu tempat) | Ikuti §2b (naming versioned, overwrite in place). |
| `docs/report/` | Findings, audit, QA, eksekusi nyata | Satu file per laporan: `YYYY-MM-DD-<topic>.md`. Jangan tulis ulang report lama untuk mengubah kesimpulan; buat report baru yang supersede. |

**Anti-cache Hermes (WAJIB)**: Plan/revisi DILARANG disimpan di `~/.hermes/cache/`, `.hermes/plans/`, atau path sementara lain. Skill `plan` default-nya menulis ke `.hermes/plans/`; untuk project repo, output itu DIALIHKAN ke `docs/plan/`. Jika draft terlanjur ada di cache: salin isinya ke `docs/plan/` dengan nama versioned, lalu daftar file cache ke owner (JANGAN hapus otomatis).

**No release claims.** Never write "released", "rilis", "published", or bump a version to a release state without evidence (tag, published artifact, verified commit) or explicit owner permission. Target version is a target, not a release.

### 2b. Plan Naming, Versioning & Day-Boundary (Anti-Redundansi)

**Penamaan file plan/revisi terikat versi project, BUKAN tanggal.**

Format default:
```
docs/plan/plan-v<VERSI_SAAT_INI>-to-v<TARGET>-<goal-slug>.md
contoh: docs/plan/plan-v0.0.12-to-v0.0.13-auth-refactor.md
```
Alternatif yang diterima: `docs/plan/rev-v<VERSI>-<milestone-slug>.md`. Pilih SATU pola per project dan konsisten; jangan campur.

DILARANG:
- Nama plan berbasis tanggal (`2026-11-10.md`, `plan-2026-11-11.md`). Besok ganti tanggal = file dobel.
- Membuat file baru hanya karena pergantian hari.
- Dua live plan untuk target versi yang sama.

**Day-boundary rule**: Jika revisi untuk version/milestone tersebut masih berjalan dan melewati pergantian tanggal, TETAP perbarui file MD yang sama secara in-place. Ganti hanya field `Terakhir diperbarui`, status, dan isi yang berubah.

File plan BARU hanya saat:
- Target version berubah (series baru), atau
- Owner menetapkan goal/revisi baru yang terpisah.

Sebelum membuat file baru WAJIB cek existing:
```
ls docs/plan/ | grep -- '-to-v<TARGET>-'
```
Jika ada, pakai file itu. Series lama yang selesai: ubah status menjadi `selesai (belum rilis)` atau `ditutup`, JANGAN hapus.

**Header WAJIB** (baris paling atas, sebelum isi):
```
# Plan: <goal> — v<VERSI_SAAT_INI> → v<TARGET>
- Versi saat ini: v<X.Y.Z> (bukti: <CHANGELOG section | git tag | commit>) | belum dikonfirmasi
- Target versi: v<X.Y.Z>
- Status revisi: draft | berjalan | blocked | selesai (belum rilis) | ditutup
- Status rilis: tidak ada rilis
- Terakhir diperbarui: YYYY-MM-DD
```
Versi saat ini mengikuti aturan internal pre-publication (baseline `0.0.1` sampai owner minta rilis). Target bukan rilis.

### 3. Cold-Start Retrieval Protocol

On session start when project mentioned:
1. Read `~/.hermes/project-notes/INDEX.md` → find project ID
2. Read ONLY `~/.hermes/project-notes/NOW/<id>.md` for that project
3. Read project's `docs/plan/` live doc (current version/target) and `CHANGELOG.md` only if needed for decisions

**Do NOT** load all NOW files. Do NOT use `session_search` as primary — it's fallback.

### 4. Automatic Update Discipline

**Every project change** (code, docs, decisions) → update applicable files:
- `CHANGELOG.md`: Add entry under `[Unreleased]` (newest-first), only for user-visible changes
- `docs/plan/plan-v<from>-to-v<target>-<goal>.md`: Overwrite in place (update header date/status) when revision state changes; new file ONLY when target version changes (§2b)
- `docs/report/YYYY-MM-DD-<topic>.md`: New file when findings are produced
- `NOW/<id>.md`: Overwrite affected sections (focus/blocker/next action)
- `INDEX.md`: Only if project metadata changed (path, access, authority)

**No waiting for user to ask.** Autonomous.

### 5. Safety: No Automatic Deletion or Migration

- Never delete or move old files in `docs/plan/`, `docs/report/`, or `NOW/` automatically.
- Old/duplicate plan or report files: list them and ask owner before any removal or migration.
- Do not access secrets, other projects' source, or services as part of doc maintenance.

---

## FILE STRUCTURE

```
~/.hermes/project-notes/
├── INDEX.md                    # Global locator (one per agent profile)
└── NOW/
    ├── canoPi-desktop.md       # One per active project
    ├── sketchbook-universe.md
    ├── khatmine-astrojs.md
    └── fovene-moments-astro.md
```

Project roots (on WSL/remote) have their own:
```
/home/user_06/projects/<project>/
├── CHANGELOG.md                # Source of truth for version history
├── README.md
├── PRD.md / SPEC.md
└── docs/
    ├── plan/                   # plan-v<from>-to-v<target>-<goal>.md (one live doc per target version)
    └── report/                 # Dated findings reports (YYYY-MM-DD-<topic>.md)
```

---

## IMPLEMENTATION WORKFLOW

### A. New Project Setup

1. Verify project exists on remote (SSH `test -d`, `test -d .git`)
2. Add row to `INDEX.md` with verified paths
3. Create `NOW/<id>.md` from template (see references)
4. Verify project's `CHANGELOG.md` exists and follows `0.0.x`
5. Create `docs/plan/` and `docs/report/` if missing (+ `.gitkeep`; no deletion of existing content)

### B. Session Start / Project Switch

```python
# Pseudocode for cold start
def load_project_context(project_alias):
    index = read("~/.hermes/project-notes/INDEX.md")
    project = find_project(index, project_alias)
    now = read(f"~/.hermes/project-notes/NOW/{project.id}.md")
    plan = read_latest_live_plan(project.repo_path + "/docs/plan/")
    return {"index_entry": project, "now": now, "plan": plan}
```

### C. On Every Change

```python
def on_project_change(project_id, change_summary, evidence):
    # 1. Update project CHANGELOG (newest-first under [Unreleased]) if user-visible
    append_changelog(project_id, change_summary, evidence)

    # 2. Overwrite live plan in docs/plan/ if revision state changed
    update_live_plan(project_id, change_summary)  # keeps version/target header

    # 3. Write new dated report in docs/report/ if findings produced
    write_report(project_id, change_summary, evidence)

    # 4. Overwrite NOW sections (focus/blocker/next/refs)
    update_now_snapshot(project_id, change_summary)

    # 5. Update INDEX if metadata changed
    if metadata_changed: update_index(project_id)
```

---

## PITFALLS & CORRECTIONS

| Pitfall | Correction |
|---------|------------|
| Versioning `NOW` files (v1, v2, date stamps) | **STOP**. `NOW` = in-place overwrite. No history inside NOW. |
| Multiple live plan files for one revision series | One live doc in `docs/plan/`. Overwrite to current state. |
| Plan file named by date (`2026-11-10.md`) | Name by version: `plan-v<from>-to-v<target>-<goal>.md` (§2b). |
| New plan file created because day changed | Forbidden. Update same file in place; header date changes only. |
| Plan/revision saved to `~/.hermes/cache/` or `.hermes/plans/` | Forbidden. Move to `docs/plan/`; list cache copy for owner to decide. |
| Writing "released"/"rilis" without evidence | Status = `tidak ada rilis` until tag/artifact evidence or owner permission. |
| Rewriting old `docs/report/` files to change conclusions | Create new dated report that supersedes. Keep old file. |
| Auto-deleting or migrating old plan/report files | List candidates, ask owner first. |
| Treating `session_search` as primary source | Use `session_search` only when direct source inaccessible. |
| Storing decisions only in memory | Write to `NOW` + `CHANGELOG` immediately. Memory = preferences only. |
| Creating `WORKING_STATE.md`, `PROJECT.md` duplicates | Use the three-file system plus `docs/plan/` and `docs/report/`. No extra files. |
| Updating CHANGELOG for every internal task | Only user-visible changes. Internal refactors → commit message only. |
| Forgetting to update INDEX when SSH path changes | INDEX update is mandatory when locator metadata changes. |
| Confusing PA CHANGELOG (decision log) with code CHANGELOG | PA uses separate authority. Document conflict in INDEX. |

---

## BIGPROMPT TRACKING

Record the originating "bigprompt" session for each project in `NOW/<id>.md` under `Referensi ringkas`:
- Session ID + timestamp
- One-line summary of vision
- Link: `@session:default/<id>`

Example for canoPi: `@session:default/20261020_203215_c0a150a6` — "Saingan Antigravity/ChatGPT, naungi 9Router+OMP+Kanban, Tauri hemat RAM."

---

## RELATED SKILLS

- `parsing-optimize` — Load first; infers when to apply this workflow
- `project-documentation` — For CHANGELOG format specifics (Keep a Changelog)
- `plan` — Its default `.hermes/plans/` output is NOT used for project repos; project plans live in `docs/plan/` (see §2, §2b)
- `session-librarian` — For finding historical sessions (fallback)

## SUPPORT FILES

- `references/dalang-mandate-decomposition-and-wsl-dispatch.md` — Dalang mandate decomposition, multi-worker dispatch, Dalang v0.0.15 task completion fix, and HOLD/completion flow.
- `references/voice-input-project-alias-resolution.md` — Fuzzy/phonetic resolution for voice/shorthand project mentions (e.g. "lu mabar" → `lumabar-open`); substring search before declaring not found.
- `references/pc-recovery-pattern-power-outage.md` — PC auto-recovery after campus power outage; systemd user services auto-start; verification from VM111; confirms Windows host as single point of failure for both SSH paths.

---

## ACCEPTANCE TESTS

1. **Cold start**: New session, user says "lanjut canoPi" → agent reads INDEX → reads NOW/canoPi-desktop.md → reads `docs/plan/` live doc → answers focus/blocker/next/version/target with evidence labels.
2. **Change propagation**: User approves PR → agent updates project CHANGELOG, overwrites live plan + NOW focus/blocker, updates INDEX timestamp if metadata changed.
3. **No versioning on NOW**: `git diff NOW/canoPi-desktop.md` shows only current state, no history accumulation.
4. **Bigprompt traceable**: `grep -r "bigprompt" ~/.hermes/project-notes/NOW/` returns session link.
5. **No release claim**: `grep -rniE "released|rilis" docs/plan/` shows no release claim unless evidence line present.
6. **Single plan location**: `grep -rn "docs/plan" <project>/` is the only plan location referenced; `.hermes/plans/` and `~/.hermes/cache/` appear only as forbidden paths.
7. **Day boundary**: Revision spans two dates → `ls <project>/docs/plan/` shows same file count; only header `Terakhir diperbarui` changed.
8. **Version naming**: `ls <project>/docs/plan/` has no date-named plan files; every plan name contains `-v<X.Y.Z>-to-v<X.Y.Z>-` or `rev-v<X.Y.Z>-`.
