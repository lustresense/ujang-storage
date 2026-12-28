# Mushaf Vector SVG & Azkar Dataset Architecture

Dokumentasi arsitektur teknis dan sumber data untuk aplikasi Al-Qur'an dan Zikir harian bergaya Azkar / Mushaf Makkah:

## 1. Dua Pendekatan Arsitektur Mushaf Digital

### Pendekatan A: Vector SVG + Hotspot Bounding Box (Pola Azkar / Mushaf Makkah / Quran.ws)
- **Karakteristik:** Setiap dari 604 halaman mushaf standar Madinah disajikan dalam format berkas vector SVG asli (rasm Utsmani standar King Fahd Complex).
- **Keunggulan:**
  1. Tampilan 100% identik dengan mushaf cetak fisik (tata letak 15 baris baku).
  2. Nol *font-rendering glitches* atau pemenggalan waqaf yang keliru di browser mobile.
  3. Tajam di semua kerapatan piksel (layar Retina / OLED) tanpa pecah.
- **Mekanisme Interaksi Ayat (Hotspot Layer):**
  - Metadata halaman (JSON) memetakan koordinat kotak ayat `text_highlights` (`x1, y1, x2, y2`) pada canvas standar `1352 x 2170`.
  - Layer SVG transparan atau elemen HTML `<div className="hotspot">` diletakkan di atas lembar mushaf dengan persentase `left: (x1/1352)*100%`, `top: (y1/2170)*100%`.
  - Sentuhan user pada koordinat ini langsung mentrigger aksi: pemutaran audio murattal, penandaan bookmark, atau pembukaan drawer terjemahan & tafsir.

### Pendekatan B: Flowable HTML Typography (Font Rasm Utsmani Digital)
- Teks mengalir dinamis via CSS (`font-family: 'Amiri', 'Traditional Arabic'`).
- Fleksibel untuk pengubahan ukuran font dan tema, namun baris teks tidak terkunci pada batas 15 baris mushaf cetak baku.

---

## 2. Inventaris Sumber Data Terverifikasi

### A. Dataset Lokal `khatmine-datascrapping` (Offline di Host)
1. **Mushaf Vector SVG (`mushaf/pages_svg/` — 209 MB):**
   - 604 berkas SVG (`1.svg` – `604.svg`).
2. **Hotspot Metadata (`mushaf/pages_json/` — 604 berkas JSON):**
   - Berisi daftar ayat, teks Utsmani lengkap, tafsir Al-Muyassar, terjemahan Sahih International, serta koordinat `text_highlights` dan `number_highlight`.
3. **Database Tafsir & Terjemahan:**
   - `muyassar.db`: SQLite database Tafsir Al-Muyassar 30 juz.
   - `azkar/translations/id_mjmaa.csv`: Terjemahan resmi bahasa Indonesia Majma' Malik Fahd (Percetakan Al-Qur'an Madinah).
4. **Zikir & Doa Harian Azkar (`azkar/json/`):**
   - `afterprayer.json` (Zikir setelah salat fardhu).
   - `amoon.json` & `asoon.json` (Zikir pagi dan petang).
   - `anoom.json` & `anoomup.json` (Zikir sebelum dan sesudah tidur).
   - `names_allah.json` (Asmaul Husna dengan penjelasan makna).
   - `roqya.json` & `roqyasuna.json` (Bacaan Ruqyah syar'iyyah).

### B. Proyek Open-Source Global `quran-ws/quran-svg`
- **Repositori:** `https://github.com/quran-ws/quran-svg`
- **Lisensi:** CC BY 4.0 (attribution waived untuk penggunaan dalam produk/aplikasi).
- **Fitur:** 604 halaman SVG edisi KFQC Hafs + 31.118 polygon ayat untuk highlight interaktif.
- **Mirror CDN:** `https://cdn.quran.ws/svg/pages/v1.1.1/hafs-kfqc/{001..604}.svg`.

---

## 3. Praktik Terbaik Pengiriman (Delivery) ke Klien

1. **Lazy Loading Aset Halaman:**
   - Karena total 604 halaman SVG berukuran ~200 MB, jangan pernah membungkus semua SVG ke dalam satu bundle JavaScript client.
   - Sajikan SVG sebagai aset statis terpisah melalui backend Bun (`/files/mushaf/svg/:page.svg`) atau CDN dengan header `Cache-Control: public, max-age=31536000, immutable`.
2. **Pre-fetching Tetangga:**
   - Saat pengguna berada di halaman `N`, pre-fetch halaman `N-1` dan `N+1` di latar belakang (`<link rel="prefetch">` atau fetch async) agar perpindahan halaman instan tanpa jeda muat.
