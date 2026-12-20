# Mandat: 11 Tiket Revisi NUI Sketchbook Universe (13 Nov 2026)

## Perintah Owner & Dokumen Acuan
Mengacu penuh pada `REVISIONS-HANDOFF-UJANG.md` (`doc_64c29c840433`).
Worktree WSL: `/home/user_06/projects/sketchbook-ujang-claude-base` branch `ujang-monorepo` via SSH port 2222.
Semua subtask wajib dikerjakan oleh worker via `delegate_task` sesuai isolasi 1 writer per domain/file.

## 10 Subtask Kecil Terisolasi
1. **task-rev-01-cover-wave-hint (REV-01):**
   - Jeda 5 detik awal setelah kamera aktif sebelum ikon petunjuk wave muncul pertama kali di cover.
   - Ikon tangan melambai dissolve berulang (fade-in -> wave -> fade-out -> ulangi).
   - Deteksi wave riil tetap aktif tanpa delay; progress bar asli tetap tampak saat lambaian.
   - File: `src/components/camera/GlobalCamera.tsx`, `app/styles/101-onboarding.css`, `src/components/camera/cover-wave-hold.css`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/global-camera-cover.test.tsx tests/components/global-camera-wave-flow.test.tsx && npx tsc --noEmit`.

2. **task-rev-02-momo-wing-continuity (REV-02):**
   - Perbaiki celah visual sambungan pangkal sayap ke tubuh Momo ("pedot/putul") agar menyatu langsung tanpa garis celah di semua pose animasi (sleep, wake, wave, flap).
   - File: `src/components/momo/momo-engine.ts`, `src/components/momo/momo-wing.ts`, `src/components/momo/momo-art.ts`, `src/components/momo/MomoAvatar.tsx`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/momo-wing.test.ts tests/components/momo-wing-engine.test.ts && npx tsc --noEmit`.

3. **task-rev-03-ruler-pinch-hint (REV-03):**
   - Tambahkan indikator visual ring/halo pinch pada handle/knob penggaris yang berkedip (`nyala -> mati -> nyala`).
   - File: `src/components/onboarding/StudentRulerSelector.tsx`, `src/components/onboarding/StudentRulerSelector.css`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/tutorial-motion-remediation.test.tsx && npx tsc --noEmit`.

4. **task-rev-04-card-reading-gate (REV-04):**
   - Kurangi durasi jeda baca dari 10.000 ms sebanyak 2/3 menjadi ~3.333 ms (`CARD_READ_MS = 3333`) pada ketiga kartu bifold.
   - Transisi unlock komunikatif: gembok membuka/berputar disusul animasi pop/pulse singkat pada ikon jempol.
   - Sinar bendera khusus kartu 1: saat Thinman mencapai bendera (`pos >= WALK_END`), bendera memancarkan berkas sinar ke gembok jempol di panel kiri.
   - File: `src/components/onboarding/tutorial-card-gate.ts`, `src/components/onboarding/TutorialBrochure.tsx`, `src/components/onboarding/TutorialThumb.tsx`, `src/components/onboarding/TutorialThumb.css`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/tutorial-card-gate.test.ts && npx tsc --noEmit`.

5. **task-rev-05-card-close-choreography (REV-05):**
   - Koreografi menutup 3 kartu bifold: panel kanan melipat ke kiri terlebih dahulu sampai buku tampak tertutup, baru flip dan shrink ke tumpukan/exit (bukan fold, flip, dan shrink simultan).
   - File: `src/components/onboarding/TutorialBrochure.tsx`, `src/components/onboarding/tutorial-timing.ts`, `app/styles/99-tutorial.css`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/tutorial-motion-remediation.test.tsx && npx tsc --noEmit`.

6. **task-rev-06-card-3-gesture-reliability (REV-06):**
   - Pastikan deteksi & pencatatan progres latihan 4 gestur kartu 3 (`Coret`/pinch, `Hapus`/fist, `Mundur`/peace, `Maju`/palm) andal dan mengupdate checklist `onToolUsed` agar tidak memblokir kelulusan kartu 3.
   - File: `src/components/onboarding/TutorialBrochure.tsx`, `src/components/drawing/hooks/useDrawingSurface.ts`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/tutorial-motion-remediation.test.tsx && npx tsc --noEmit`.

7. **task-rev-07-number-selector-hand-icons (REV-07):**
   - Pindahkan ring konfirmasi pilihan angka dari bawah ke slot atas ribbon.
   - Ganti ikon glyph batang abstrak dengan representasi ilustrasi tangan asli 1, 2, dan 3 jari yang jelas.
   - File: `src/components/ui/GestureRing.tsx`, `src/components/onboarding/StudentRulerSelector.tsx`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/camera tests/input && npx tsc --noEmit`.

8. **task-rev-08-tebakan-momo-hand-gestures (REV-08):**
   - Semua aksi di panel Tebakan Momo (Top-3 opsi, override, gambar lagi) memakai gestur jari dan ikon pose tangan yang jelas (bukan angka Romawi).
   - Mekanisme security lock kandidat lain tetap dipertahankan.
   - File: `src/components/decision/DecisionPanel.tsx`, `src/components/decision/DecisionPanel.css`, `src/components/prediction/Top3PredictionPopup.tsx`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/camera tests/input && npx tsc --noEmit`.

9. **task-rev-09-10-sticker-stamp-ui (REV-09 & REV-10):**
   - Animasi transformasi pembentukan gambar menjadi kartu stiker kertas + tape + label saat transisi dari keputusan HITL.
   - Pusatkan ring Lempar di tengah tepat di bawah stiker dengan ikon jempol dan petunjuk arah ke dunia Thinman.
   - Ikon Gambar lagi berupa telapak tangan terbuka, tidak tertutup mini kamera.
   - File: `src/components/drawing/StickerStamp.tsx`, `src/components/drawing/StickerStamp.css`, `src/app/SketchbookApp.tsx`.
   - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/sticker-stamp.test.tsx && npx tsc --noEmit`.

10. **task-rev-11-sticker-mode-gesture-fix (REV-11):**
    - Perbaiki masalah gestur dan progress ring tidak merespons di mode stiker: pisahkan blokir tinta canvas dari pelacakan gesture kamera saat stiker siap (`MODE_CANVAS_STAMP_READY`) agar `handPose` tetap aktif.
    - File: `src/components/drawing/DrawingScreen.tsx`, `src/components/drawing/hooks/useDrawingSurface.ts`, `src/input/gesture-mode.ts`.
    - Acceptance: `export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH && cd /home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation && npx vitest run tests/components/sticker-stamp.test.tsx && npx tsc --noEmit`.

## Subtask Verifikasi Akhir
11. **task-report-verification:**
    - Validasi monorepo `python3 scripts/bump_version.py --check`.
    - Vitest full suite `npx vitest run tests/camera tests/nui-lab`.
    - Typecheck `npx tsc --noEmit` dan Lint `npx next lint`.
    - Laporan pengujian komprehensif 11 tiket revisi ke Owner.

## Kriteria Selesai (Acceptance Global)
- Di worktree WSL `/home/user_06/projects/sketchbook-ujang-claude-base/frontend/implementation`:
  - `npx vitest run tests/components tests/camera tests/nui-lab` exit 0.
  - `npx tsc --noEmit` exit 0.
  - `npx next lint` exit 0.
  - `python3 scripts/bump_version.py --check` ok.
