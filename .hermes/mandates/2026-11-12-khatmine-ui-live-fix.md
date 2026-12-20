# Mandat: Ulangi Eksekusi & Live Verifikasi Revisi UI Mobile Khatmine
**Tanggal:** 2026-11-12
**Mandat ID:** m20261112-khatmine-ui-live-fix
**Status:** AKTIF
**Repo Target:** `/home/user_06/projects/khatmine` (WSL user_06@10.252.173.211:2222)
**Branch:** `can`
**Goal:** Memperbaiki seluruh cacat visual, overlap, unicode bug, dan kelengkapan 13 butir revisi UI mobile Khatmine, dengan pengujian langsung di browser mobile Playwright.

## Cacat Terbukti Hasil Audit Live Browser:
1. IntroLoader splash overlay mengunci viewport dan lambat unmount.
2. Dock navbar bawah menimpa tombol aksi dan footer di /dashboard, /schedule, /reader, /prayer, /account (kurang padding-bottom scroll).
3. Tombol hero "Jadwal" di dashboard tidak ber-outline pill 1px (optical parity hilang).
4. Navigasi jadwal di /schedule tertutup dock dan belum zero-wrap 3-segment ringkas di area pandang utama.
5. Unicode escape string bocor di JSX text: `\u2019`, `\u0633`, `\u2705`.
6. Toggle Jadwal/Kiblat di /prayer masih rounded-16px, belum pure pill 999px.
7. Support button "Sedekah kolak" kontras gelap rendah.
8. Reader text contrast pada kertas Madinah pudar.
9. Unit test KhatmineContext & BottomTabBar gagal.
