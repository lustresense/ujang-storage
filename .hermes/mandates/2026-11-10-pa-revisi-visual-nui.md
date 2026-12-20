# Mandat: Revisi Visual & NUI PA Sketchbook Universe (10 November 2026)

## Deskripsi
Memperbaiki cacat visual dan NUI pada worktree `ujang-monorepo` di WSL (`/home/user_06/projects/sketchbook-ujang-claude-base`):
1. Posisi kamera mini PIP dipindah dari kiri atas ke pojok kiri bawah (`bottom: 24px, left: 24px`) di semua rute post-cover.
2. TutorialBrochure: Ganti tombol kotak kaku `Lanjut` dengan circular ring thumb NUI, perbaiki copy hint gestur kartu 1 ke drag manual Thinman, dan perlambat animasi GSAP timeline agar terasa seperti buka buku fisik.
3. Setup warmup background untuk mitigasi coldstart MediaPipe dan siapkan struktur gestur kombo.
4. Acceptance: Vitest test suite lulus dan `npm run build` sukses di WSL.

## Tasks
- [ ] T1: Pindah kamera mini PIP ke kiri bawah di `60-global-camera.css` & selaraskan `GlobalCamera.tsx`
- [ ] T2: Refactor UI Lanjut TutorialBrochure ke Circular Ring Thumb NUI, update copy hint gestur kartu 1, dan perlambat timeline GSAP
- [ ] T3: Tambahkan MediaPipe warmup / pre-init saat cover / idle untuk mitigasi coldstart latency
- [ ] T4: Verifikasi Vitest dan build Next.js di WSL via SSH
