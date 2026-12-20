# Principles for High-Impact Academic & SINTA/Q1 Engineering Papers

Catatan dan panduan praktis penyusunan naskah ilmiah internasional (IEEE Transactions / Scopus Q1 / SINTA 1) berbasis rekayasa perangkat lunak, NUI, dan Human-in-the-Loop.

## 1. Judul & Hook (Anti-Tentative)
- **Larangan Judul Lemah:** Hindari judul pasif atau tentatif seperti *Designing...: A Joint System Proposal* atau *Preliminary Exploration of...*. Reviewer dan pembaca langsung menganggapnya belum matang.
- **Pola Judul Kuat:** Gunakan struktur hook yang menyerang akar masalah kognitif/teknis diikuti arsitektur solusi konkret. Contoh:
  * *Beyond Passive Acceptance: A Scaffolded Human-in-the-Loop Game Architecture with Touchless Mid-Air Sketching for Critical AI Literacy*
  * *Mitigating Automation Bias in Middle School AI Literacy Through Touchless Mid-Air Sketching and Scaffolded Human-in-the-Loop Interaction*

## 2. Pantangan Watered-Down Prose
- Jangan mereduksi naskah menjadi draf pendek 2-3 halaman yang dangkal demi menghindari tuduhan overclaim. Naskah jurnal bereputasi tinggi wajib mempertahankan kedalaman teknis:
  1. **Formulasi Matematis Nyata:** Sertakan pemodelan formal seperti persamaan One Euro filter velocity cutoff, matriks transformasi affine shear sayap, toleransi fisik coyote time/jump buffer, dan fungsi biaya kognitif (CFF).
  2. **Bukti Verifikasi Software:** Tampilkan matriks pengujian konkret (misal 558/558 unit suite Vitest, zero static type errors, 19/19 Playwright automated journeys).
  3. **Bukti Visual Wajib:** Sertakan minimal 4-7 figur arsitektur, diagram state, dan screenshot antarmuka resolusi tinggi dengan caption mandiri (*self-contained*).

## 3. Format Tabel Dua Kolom IEEE
- Tabel multi-kolom yang padat wajib menggunakan lingkungan `table*` dua kolom penuh dengan `\begin{tabularx}{\textwidth}` agar teks tidak saling tumpang tindih atau keluar margin (*overfull hbox*).

## 4. Etika Kolaborasi & Pembagian Kontribusi (CRediT)
- Dalam proyek kolaboratif mahasiswa/partner (misal Client Web Game vs Backend Model Neural):
  1. Cantumkan deklarasi kontribusi transparan (*CRediT Authorship Statement*).
  2. **Penyelesaian Gap Kosakata (Cross-Taxonomy Affordance Bridge):** Jika dataset/model partner memiliki label yang berbeda dari level permainan (misal model QuickDraw vs level platformer), jangan klaim model sudah dilatih ulang jika belum terbukti. Rumuskan secara formal sebagai *Cross-Taxonomy Semantic Affordance Bridge* yang memetakan kelas model ke mekanik fisik game.
  3. **Pemisahan Uji Software vs. Uji Klinis Manusia:** Pisahkan secara tegas antara verifikasi software yang sudah 100% lulus dengan pengujian manusia/klinis yang masih berupa protokol praterdaftar (Randomized Controlled Trial dengan metrik *Appropriate Reliance Index* dan *Overreliance Rate*).
