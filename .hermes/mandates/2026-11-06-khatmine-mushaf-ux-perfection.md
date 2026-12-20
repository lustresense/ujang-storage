# Mandat Penyempurnaan Khatmine: Mushaf Per Halaman (Azkar Style), AssistiveTouch UI, Book List, GPS Prayer & Qibla Finder

## Instruksi PO (Verbatim)
"yaudah lu plan lebih dalam hasil lu itu, lu plan sendiri lengkap rinci dan jadiin mandat langsung dikerjakan. terus kasih ke gw nanti kalo udah selesai semua."

## Rincian Perbaikan & Scope
1. **Langkah 1: Viewport Anti-Bug & Mobile CSS Hardening (`apps/client/src/shared/**`)**
   - Perbaiki horizontal overflow di iOS Safari/Android (viewport zoom-out glitch).
   - Terapkan `overflow-x: hidden`, `width: 100%`, `safe-area-inset-bottom/top`.
   - Perbaiki tabbar bottom navigation agar tidak menimpa teks ayat dan tersembunyi saat di mode reader.
   - Ubah label route `'tPrayer'` menjadi label rapi `'Jadwal' / 'Prayer'`.

2. **Langkah 2: Engine Mushaf 604 Halaman & Simbol Nomor Ayat (`packages/domain/src/quran/**`)**
   - Pemetaan ayat ke 604 halaman mushaf standar Madinah.
   - Penambahan tanda akhir ayat dekoratif `۝` + nomor ayat angka Arab timur (`۝١`, `۝٢`) di ujung setiap ayat.
   - Implementasi API domain `getPageVerses(pageNumber)` (1–604).
   - Unit test di `packages/domain/tests/quran.test.ts` pass exit 0.

3. **Langkah 3: UI Reader Per Halaman, AssistiveTouch & Quran Hub Book List (`apps/client/src/features/quran/**`)**
   - Mode Reader Per Halaman murni teks Arab standar mushaf Madinah.
   - Floating AssistiveTouch transparan dengan menu pop-up (checklist toggle terjemahan drawer, latin, font size, bookmark).
   - Drawer terjemahan terpisah (tidak menumpuk di lembar mushaf).
   - Quran Hub (`/quran`) dengan Book List:
     * Lanjut Jadwal (target khatam & halaman terakhir).
     * Custom Bookmarks (penanda halaman bebas).
     * Mode Selector (Mushaf 604 Halaman vs Daftar 114 Surah).

4. **Langkah 4: GPS Prayer, Searchable City Modal & Qibla Compass (`packages/domain/src/prayer/**` & `apps/client/src/features/prayer/**`)**
   - Tombol Auto-GPS Geolocation untuk hitung otomatis detik itu juga.
   - Searchable City Modal (database kabupaten/kota Indonesia + pencarian instan responsif).
   - Qibla Compass interaktif berbasis formula spherical trigonometry `adhan-js`.
   - Unit test di `packages/domain/tests/prayer.test.ts` pass exit 0.
