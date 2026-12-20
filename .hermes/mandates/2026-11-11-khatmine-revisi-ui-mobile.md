# Mandat: Eksekusi Revisi UI/UX Mobile Khatmine (13 Item)
**Tanggal:** 2026-11-11
**Mandat ID:** 2026-11-11-khatmine-revisi-ui-mobile
**Status:** AKTIF (Masa HOLD dibuka Owner untuk eksekusi via Dalang)
**Repo Target:** `/home/user_06/projects/khatmine` (WSL via SSH `10.252.173.211:2222`)
**Baseline Branch:** `can`
**Rujukan Spesifikasi:** `/home/user_06/projects/khatmine/docs/plan/2026-11-10-revisi-ui-mobile.md`

## 1. Tujuan Mandat
Mengeksekusi 13 item perbaikan antarmuka mobile, tipografi, interaksi mushaf, dan fitur jadwal/kiblat/ibadah anti-slop AI pada Khatmine Preact+Capacitor di WSL, menggunakan sumber data halal dan berlisensi terbuka resmi (tanpa scraping/ekstraksi APK Azkar).

## 2. 13 Item Perbaikan
1. **Floating Navbar Dock (`kh-nav-dock`):** Hapus background/footer solid di bawah pill navbar; passthrough transparan dan glassmorphism murni (`rgba(20, 31, 24, 0.62)`, blur 28px).
2. **Hero Buttons Anti-Slop (`kh-hero-buttons`):** Ubah "Lanjut membaca" & "Jadwal" ke pill geometry (`border-radius: 999px`), tombol "Jadwal" hairline stroke 1px seimbang.
3. **Schedule Pagination 3-Segment (`kh-schedule-nav`):** Kontrol 3 segmen compact (`<`, `...`, `>`) untuk cegah line-wrapping pada layar 360px-390px.
4. **Tipografi Mushaf & Single-Ring Ayah (`kh-reader-mushaf`):** Skala font Arab diperbesar (`clamp(28px, 6.2vw, 36px)`), single clean ring CSS badge tanpa tabrakan glyph `\u06DD`.
5. **Scroll Dynamics Imersif Reader (`kh-reader-scroll`):** Auto-hide navbar atas & bawah saat scroll down dengan transisi dissolve judul/juz; quick settings tetap melayang di pojok kanan atas; reveal saat scroll up.
6. **Arah Kiblat Sensor-Gate (`kh-qibla-compass`):** Hapus toggle kota manual di tab Kiblat; pill toggle 999px; panggil `enableCompass()` + GPS sensor gate; default 2D Live Gyro, opsi AR Camera.
7. **Perbaikan CSS `/account` & Pengaturan Global (`kh-account-settings`):** Samakan token CSS `.segmented` dan `.btn.dark`, hilangkan default UA styling; lengkapi pengaturan global (Tampilan, Mushaf, Salat, Rencana, Cloud, Support).
8. **QuickSettingsDrawer "Sedekah kolak" (`kh-quick-settings`):** Tambah tautan pil "Sedekah kolak" (`https://trakteer.id/khatmine/tip`) tepat di atas tombol "Pengaturan lebih lanjut".
9. **Jadwal Salat & KHGT Muhammadiyah (`kh-prayer-khgt`):** Kalender Hijriah offline-first KHGT Muhammadiyah (`hijriyah-khgt` MIT) + stepper koreksi manual; setting jadwal salat parity Azkar REA (Auto Location, 24+ metode, Madhab, koreksi 6 waktu, notifikasi per-salat).
10. **Mushaf Reader & Indeks Lanjutan (`kh-ayah-sheet`):** `AyahActionSheet` per-ayat (Tafsir resmi Quran.com/QuranEnc CC0, Audio EveryAyah/MP3Quran API, Share Canvas, Bookmark spesifik ayat); indeks 3 segmen + search cepat; 4 preset warna kertas.
11. **Engine Khatam di Dalam Mushaf (`kh-portion-boundary`):** Highlight visual batas awal/akhir target harian di reader + CTA kontekstual "Selesaikan Porsi Hari Ini".
12. **Ibadah & Ramadan Tracker (`kh-ibadah-tracker`):** Prayer tracker 5 waktu + bar konsistensi 7 hari; Fasting tracker (Ramadan, Qadha, Sunnah KHGT); tabel Imsakiyah bulanan siap ekspor.
13. **Dzikir Bada Salat & Smart Reminders (`kh-dzikir-sunnah`):** Dzikir counter tap-anywhere + auto-next (Hisnul Muslim MIT/PD); smart reminders sepertiga malam (`SunnahTimes`), Dhuha, dan Al-Kahfi Jumat.

## 3. Kebijakan & Larangan Mutlak
- Strict Clean Upstream: 0 scraped data/assets. Dilarang keras memakai file ekstrak APK Azkar atau folder scraping.
- Anti-Slop: Tidak ada rounded seragam 12-16px, border kaku 2px, atau konsentris double-ring.
- Wayang dilarang build penuh / dev server serentak (resiko OOM WSL); build dilakukan terkontrol oleh Dalang di akhir.
- acceptance criteria wajib exit 0 pada pengujian terisolasi unit/file terkait.
