# Mandat: NUI Persistent Player Hand-Lock, Low-Light Robustness, dan Onboarding Camera Header (13 Nov 2026)

## Perintah Owner & Dokumen Acuan
Mengacu penuh pada `HANDOFF-UJANG-NUI-HANDLOCK-ONBOARDING-CAM-2026-11-13.md`.
Worktree WSL: `/home/user_06/projects/sketchbook-ujang-claude-base` branch `ujang-monorepo` via SSH port 2222.

## Dua Subtask Utama
1. **NUI Hand-Only & Persistent Player Lock:**
   - Audit konsistensi primary hand lock lintas komponen: `wave-tracker.ts`, `thumb-tracker.ts`, `gameplay-hand-driver.ts`, `mediapipe-input.ts`, `hand-stroke-pipeline.ts`, `hand-cursor-store.ts`.
   - Perbaiki celah multi-hand / takeover pada canvas drawing dan gameplay.
   - Pasang fail-safe state NEUTRAL bila tracking hilang atau identitas tangan ambigu.
   - Evaluasi low-light baseline dan CLAHE auto-switch.
2. **Onboarding Camera Header (SATU Cover):**
   - Verifikasi tidak ada landing page / cover kedua.
   - Audit layout, kontras, dan transisi `Sketchbook Universe` / `.eyebrow` saat kamera aktif.
   - Verifikasi 4 kalimat Momo di `guide-script.ts` tampil lengkap dan berurutan sebelum cincin konfirmasi.

## Kriteria Selesai (Acceptance)
- Di worktree WSL `/home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation`:
  - `npx vitest run tests/camera tests/nui-lab` exit 0.
  - `npx tsc --noEmit` exit 0.
  - `npx next lint` exit 0.
- Laporan formal diserahkan ke Owner mengikuti struktur Seksi 8 handoff.
