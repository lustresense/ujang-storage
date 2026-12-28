# Halal Quran Font & Azkar Responsive Layout Architecture

Petunjuk teknis penerapan tipografi Al-Qur'an 100% Halal/Open Source dengan layout responsif ala aplikasi Azkar / Mushaf Madinah:

## 1. Realita Lisensi Font Al-Qur'an Populer
Banyak aplikasi Al-Qur'an populer (termasuk Azkar) menggunakan font warisan:
- **`_PDMS_Saleem_QuranFont`:** Milik Pakistan Data Management Services (PDMS). Statusnya *freeware restricted*: boleh diunduh gratis untuk penggunaan pribadi, namun **dilarang diredistribusi/dibundel dalam aplikasi komersial/publik** tanpa lisensi tertulis dari PDMS.
- **`QuranNumbers.ttf` / `QuranTitles.ttf`:** Font internal buatan pengembang via FontForge berbasis area PUA (`0xE900`). Tidak memiliki lisensi terbuka.

## 2. Solusi Font 100% Halal, Legal & Open Source
Untuk produk yang halal dan aman secara hukum kekayaan intelektual (HAKI):
1. **`KFGQPC Uthmanic Hafs` (Kompleks Percetakan Raja Fahd, Madinah):**
   - Rasm Utsmani resmi Mushaf Madinah karya Syaikh Utsman Thaha.
   - Lisensi *KFGQPC Royalty-Free*: Bebas digunakan, disalin, dan dibundel dalam aplikasi Al-Qur'an tanpa biaya, selama berkas font tidak diubah atau dijual terpisah.
2. **`Amiri Quran` (AlifType / Khaled Hosny):**
   - Rasm Utsmani Madinah murni dengan ligatur tajwid dan waqf lengkap.
   - Lisensi **SIL Open Font License 1.1 (OFL)**: 100% bebas komersial, bebas bundel, dan bebas modifikasi.

## 3. Format Penulisan & Layout Responsif Plek Azkar
Agar tampilan Al-Qur'an pas di semua jenis dan ukuran layar HP (tanpa glitch font dan zero horizontal overflow):

### A. Kontainer & Tipografi Teks
```css
.mushaf-container {
  width: 100%;
  max-width: 640px;
  margin: 0 auto;
  direction: rtl;
  text-align: justify;
  text-justify: inter-word;
  font-family: 'UthmanicHafs', 'AmiriQuran', 'Amiri', serif;
  font-size: clamp(1.48rem, 4.5vw, 2.05rem);
  line-height: 2.45;
  word-spacing: 2.5px;
  font-feature-settings: "cv01" on, "cv02" on, "liga" on, "calt" on;
}
```

### B. Ornamen Nomor Akhir Ayat (Rosette Badge)
Gunakan komponen inline SVG rosette 8 kelopak dengan aksen emas (`#E4D1AF`, border `#8C6839`) berisi angka numerik Arab timur (`١, ٢, ٣...`):
- `display: inline-flex; vertical-align: middle; margin: 0 4px;`
- Mengalir langsung di akhir teks setiap ayat, sehingga teks ter-justify secara alami dan tidak merusak baris.

### C. Header & Interaksi Touch
- **Header 3 Kolom:** Tombol back (`<`), judul tengah (`Bagian X` · `Surah` · `Halaman`), tombol bookmark & menu sliders.
- **Drawer Bottom Sheet:** Mengetuk ayat memicu highlight latar transparan (`rgba(62, 122, 71, 0.16)`) dan membuka drawer terjemahan resmi Kemenag RI dari bawah layar.
