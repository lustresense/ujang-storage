# Versioning & Snapshot Rules for Project Context

## 1. NOW vs CHANGELOG Distinction

- **NOW (`~/.hermes/project-notes/NOW/<id>.md`)**:
  - Operational working checkpoint (current focus, blockers, next action, verified runtime facts).
  - **NEVER versioned.** Do not add version numbers, release tags, or historical log blocks to NOW.
  - **In-place overwrite only.** Every milestone or focus change completely overwrites the relevant section.
  - Keeps the file concise and readable for instant cold-start retrieval.

- **CHANGELOG (`<project_root>/CHANGELOG.md`)**:
  - Cumulative, historical, immutable log of changes.
  - Formatted newest-first following Keep a Changelog.
  - Starts at `0.0.1` (`0.0.x`).
  - **Internal Pre-Publication Rule**: During internal development before public release, package manifests (`package.json`, `Cargo.toml`, etc.) stay at the baseline version (e.g. `0.0.1`). All additions, fixes, and architectural milestones are accumulated under `## [Unreleased]`. The version only bumps to `0.0.2` or higher upon explicit user instruction to publish or release.

## 2. Autonomous Documentation Updates

Whenever changes occur on a project (new contract, test suite additions, refactors, docs):
- **DO NOT wait for user instruction.** Update `CHANGELOG.md` under `[Unreleased]`, overwrite `NOW/<id>.md`, and sync `INDEX.md` immediately and autonomously.
- This maintains agent workflow hygiene and prevents context drift.

## 3. Bigprompt Tracking Distinction

When the user asks to recall "the session where I first told you about this concept / there was a bigprompt":
- **Project Product Vision**: E.g., canoPi product concept (`@session:default/20261020_203215_c0a150a6` — all-in-one Kanban + 9Router smart routing + OMP to CNP + Tauri/Rust).
- **Workflow / Meta Framework**: E.g., project-notes three-file discipline (`INDEX.md` + `NOW/<id>.md` + `CHANGELOG.md`) originating from `@session:default/20261025_153402_afc4d7c7` (`PROMPT_UJANG_PROJECT_CONTEXT.md`).
- Clarify or inspect the exact domain intended before answering.

## 4. Plan/Revision File Naming (docs/plan/)

Pola default (satu file live per target version):
```
docs/plan/plan-v<VERSI_SAAT_INI>-to-v<TARGET>-<goal-slug>.md
docs/plan/plan-v0.0.12-to-v0.0.13-auth-refactor.md
```
Pola alternatif (pilih satu per project, konsisten): `docs/plan/rev-v<VERSI>-<milestone-slug>.md`

### Contoh header (wajib)
```markdown
# Plan: Auth refactor — v0.0.12 → v0.0.13
- Versi saat ini: v0.0.12 (bukti: CHANGELOG.md section [0.0.12] / commit abc1234) | belum dikonfirmasi
- Target versi: v0.0.13
- Status revisi: berjalan
- Status rilis: tidak ada rilis
- Terakhir diperbarui: 2026-11-12
```

### Aturan
- Nama file: versi + goal slug. Tanggal TIDAK masuk nama.
- Pergantian hari saat revisi masih berjalan: edit file yang sama in place. Hanya `Terakhir diperbarui` (dan isi yang berubah) yang bergerak.
- File baru hanya jika target version berubah atau owner menetapkan goal terpisah.
- Sebelum buat file: `ls docs/plan/ | grep -- '-to-v<TARGET>-'`. Jika ada, pakai.
- Series selesai: status `selesai (belum rilis)` atau `ditutup`. Tidak dihapus.
- Status rilis tetap `tidak ada rilis` sampai ada evidence (tag/artifact/commit) atau izin owner.

### Timeline contoh (anti-redundansi)
| Tanggal | Aksi | File |
|---------|------|------|
| 2026-11-10 | Mulai revisi ke v0.0.13 | `docs/plan/plan-v0.0.12-to-v0.0.13-auth-refactor.md` dibuat |
| 2026-11-11 | Lanjut revisi, ganti header tanggal | file sama, di-overwrite in place |
| 2026-11-12 | Target naik ke v0.0.14, series lama ditutup | file v0.0.13 status `ditutup`; `plan-v0.0.13-to-v0.0.14-<goal>.md` dibuat |

## 5. Anti-Cache Hermes

- Rencana/revisi project tidak boleh hidup di `~/.hermes/cache/` atau `.hermes/plans/`.
- Draft tak sengaja di sana: pindahkan konten ke `docs/plan/` (nama versioned), lalu daftar path cache ke owner. Jangan hapus otomatis.
- Laporan temuan/audit/QA/eksekusi nyata masuk `docs/report/YYYY-MM-DD-<topic>.md`, bukan cache.

