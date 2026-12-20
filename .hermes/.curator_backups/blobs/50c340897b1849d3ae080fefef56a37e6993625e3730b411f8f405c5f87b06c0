# Anti-Slop Card Styling and Modal Portal Discipline

Lessons and proven patterns for modern mobile web applications:

## 1. Card Selected / Active State Anti-Slop (No Loud 2px Colored Stroke)
- **Problem:** AI-generated UI template secara refleks memasang border tebal 2px warna ngejreng (misal `border: 2px solid var(--accent); box-shadow: inset 3px 0 var(--accent);`) saat card atau accordion dipilih/dibuka. Pada tema natural (seperti Cream/Meadow), ini menciptakan "kotak penjara" kontras tinggi yang kaku dan berbau AI slop murahan (Tell #4 di doktrin Anthropic Design).
- **Aturan:** Jangan pernah gunakan stroke tebal berwarna mencolok pada selected/expanded card.
- **Solusi Elegan:** Pertahankan 1px hairline border netral lembut (`border: 1px solid var(--border-strong)` atau `rgba(0,0,0,0.12)`), padukan dengan soft micro-elevation (`box-shadow: 0 4px 18px rgba(0,0,0,0.06)`), dan background tint shift yang sangat halus. Kontras aktif harus bersumber dari tipografi dalam card, rotasi icon chevron, dan tombol aksi, bukan outline kotak mencolok.

## 2. CSS Transform Trapped Modal Bug (`position: fixed` Off-Screen Drop di iOS Safari)
- **Problem:** Modal/sheet (`.backdrop` dengan `position: fixed; inset: 0; align-items: end;`) tiba-tiba tidak muncul atau terpotong saat dipencet di perangkat mobile ("pas dipencet setting ga keluar").
- **Root Cause:** Bila elemen modal dirender di dalam container yang memiliki CSS `animation` (misal `animation: appear`) atau properti `transform` (`matrix(...)`, `translateY(...)`), spesifikasi W3C CSS Transforms menetapkan bahwa container bertransformasi tersebut menjadi **containing block** bagi semua turunan `position: fixed`. Akibatnya, `.backdrop` dan `.sheet` berposisi relatif terhadap tinggi elemen halaman yang panjang (bisa 900px+), sehingga sheet terdorong jatuh ke bawah viewport (off-screen) dan tertutup bilah Safari / bottom nav.
- **Solusi Wajib:** SELALU bungkus render modal, bottom sheet, dan backdrop menggunakan React/Preact Portal (`createPortal(modalJSX, document.body)`) atau mount di root `AppShell` di luar container rute bertransformasi.

## 3. Reading Surfaces Dark Mode Anti-Blind
- **Problem:** Ketika tema dark aktif (`[data-theme="dark"]`), lupa mengubah warna kertas/buku bacaan membuat lembaran putih silau (`#FFFDF2` / `#ffffff`) menyala di tengah UI gelap, merusak mata pengguna.
- **Solusi:** Seluruh surface kertas membaca wajib adaptif terhadap mode gelap (`:root[data-theme="dark"] .reader-paper { background: var(--bg-panel); color: var(--text); }`), dengan rosette nomor ayat emas adaptif dan border yang diredam.

## 4. Arabic Mushaf Typography & Waqf Marks Preservation
- **Problem:** Memotong tanda waqaf atau memaksakan aturan tipografi latin (`word-spacing: 2px`, `text-justify: inter-word`) pada teks mushaf Arab membuat kata-kata merenggang canggung, memutus ligatur kaligrafi, dan merusak hukum bacaan tajwid.
- **Solusi:**
  - Gunakan dataset mushaf lengkap (misal Kemenag RI / DigitalKhatt) yang menyertakan tanda waqaf resmi (Qaf-Lam `ۗ`, Sad-Lam `ۖ`, Jim `ۚ`, Lam-Alif `ۙ`, Mim `ۘ`, Saktah `ۜ`).
  - Jangan gunakan `word-spacing` artifisial atau `text-justify: inter-word`. Biarkan kerning dan ligatur alami font mushaf (KFGQPC Madinah / PDMS Saleem Azkar) bekerja rapat edge-to-edge dengan line-height lega (2.45) agar harakat tidak bertabrakan.

## 5. Quick Settings Drawer vs Full Page Redirect
- **Problem:** Mengklik avatar profil di dashboard jangan langsung me-redirect pengguna ke halaman akun/pengaturan penuh yang berat.
- **Solusi:** Buka drawer/slide-over ringan dari KANAN yang menyediakan toggle cepat (Tema Otomatis/Terang/Gelap, Bahasa, Notifikasi), dengan tombol footer ("Pengaturan lebih lanjut →") yang baru mengarahkan ke full page `/account` untuk konfigurasi mendalam (ganti nama, reset plan, dll.).
