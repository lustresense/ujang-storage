# Changelog

## [Unreleased]
### Fixed
- Fail closed on unverified acceptance provenance; prevent released lease from re-entering quiescence.
### Changed
- Fase 1: SQLite, epoch fencing, WSL probe dan verifier masih dalam pengembangan; exit gate belum terpenuhi.
- Harness `real_wsl_l3_l4_harness.py` mencampur skenario sintetis dan tidak memenuhi acceptance L3/L4; klaim PASS sebelumnya dibatalkan.
- Rekaman `acceptance-phase1.json` terdahulu tidak valid; gate fail-closed sampai bukti aktual diverifikasi.
- Unit/remote tests terpisah dari acceptance; selftest tidak boleh melaporkan kelulusan penuh berdasarkan label.
- Native approvals deny patterns terpasang setelah backup; gateway reload belum diverifikasi.

### Added
- Harness riil L3/L4 (`real_wsl_l3_l4_harness.py`) mencakup tes 8–17 (invented pass, class B quarantine, baseline ancestry, shared realpath, setsid process escape via real WSL process, WSL disconnect quarantine, commit/push recovery, restart reconciliation, second session stale epoch fencing).
- Watchdog-local bounded decision callbacks approved by PO after native V-04c timeout discrepancy.
- Sandbox unit/native L2 tests: critical fail-closed, noncritical fail-open, preserved block/context, bounded capacity, late result discard, nonblocking event queue, SQLite deadline audit.
- Verification scripts, sandbox SSH probe, native scripted-child identity mapping and agent cron wakeAgent=false test.

## [0.0.1] - 2026-11-04
### Added
- Initial verification artifacts only, not a production release. Hermes core unchanged.
