# PENS Buku Progres PA / Sarjana Terapan LaTeX Architecture

 Panduan implementasi dokumen Buku Progres Proyek Akhir (PA) D4 / Sarjana Terapan PENS dari format DOCX ke modular LaTeX.

## 1. Aturan Tipografi & Tata Letak (A4 PENS)
- **Kertas & Margin:** A4 (`21.0 x 29.7 cm`), margin seragam 2.54 cm (`top=2.54cm, bottom=2.54cm, left=2.54cm, right=2.54cm`).
- **Huruf:** Times New Roman 12 pt (`\usepackage{times}` atau `newtxtext`), 1.5 spasi (`\onehalfspacing` via `setspace`), indentasi paragraf 1 cm (`\setlength{\parindent}{1cm}`).
- **Format Judul Bab:** Rata tengah, all-caps, tebal, nomor bab dan judul terpisah baris:
  ```latex
  \usepackage{titlesec}
  \titleformat{\chapter}[display]
    {\normalfont\bfseries\centering}
    {\chaptertitlename\ \thechapter}
    {0.5ex}
    {\MakeUppercase}
  \titlespacing*{\chapter}{0pt}{-20pt}{20pt}
  ```
- **Subbab:** All-caps tebal rata kiri (`\titleformat{\section}{\normalfont\bfseries}{\thesection}{1em}{\MakeUppercase}`).
- **Kutipan Panjang (>2 baris):** Font 10 pt, masuk 10 mm kiri-kanan, tanda petik ganda.

## 2. Aturan Objek & Caption
- **Gambar:** Rata tengah, jeda 1 baris atas-bawah. Caption di bawah gambar, tebal tanpa titik dua:
  ```latex
  \captionsetup[figure]{labelfont={bf},name={Gambar},labelsep=space,justification=centering}
  ```
- **Tabel:** Rata tengah, jeda 1 baris atas-bawah. Caption tebal di atas tabel:
  ```latex
  \captionsetup[table]{labelfont={bf},name={Tabel},labelsep=space,justification=centering}
  ```
  Satu tabel maksimal 1 halaman (tidak boleh lintas halaman tanpa memecah nomor tabel).
- **Persamaan Matematika:** Masuk 10 mm dari margin kiri, penomoran rata kanan tebal:
  ```latex
  \begin{equation}
  \hat{x}_t = \alpha x_t + (1 - \alpha) \hat{x}_{t-1} \tag{Persamaan 3.1}
  \end{equation}
  ```

## 3. Struktur Berkas Modular
- `main.tex`: Preamble, geometry, packages, redefinisi istilah bahasa Indonesia, TOC, dan include bab.
- `cover.tex`: Format sampul resmi Sarjana Terapan TRM PENS.
- `bab1.tex` s/d `bab5.tex`: File modular konten bab 1 (Pendahuluan), bab 2 (Kajian Pustaka), bab 3 (Desain Sistem), bab 4 (Eksperimen & Analisis), bab 5 (Penutup).
- `pustaka.bib`: Database sitasi BibTeX.
- `lampiran.tex`: Berkas lampiran dan listing kode.

## 4. Jebakan Kompilasi LaTeX & Solusinya
1. **Babel Indonesian Error:**
   - *Masalah:* `\usepackage[indonesian]{babel}` gagal pada paket standar TeX Live (`texlive-latex-base`/`recommended`) di Debian/Ubuntu dengan error `Package babel Error: Unknown option 'indonesian'`.
   - *Solusi:* Jangan gunakan babel untuk bahasa Indonesia. Cukup definisikan istilah langsung di `main.tex`:
     ```latex
     \renewcommand{\chaptername}{BAB}
     \renewcommand{\contentsname}{DAFTAR ISI}
     \renewcommand{\bibname}{DAFTAR PUSTAKA}
     \renewcommand{\figurename}{Gambar}
     \renewcommand{\tablename}{Tabel}
     ```
2. **BibTeX Style Missing (`IEEEtran.bst`):**
   - *Masalah:* `IEEEtran.bst` butuh paket `texlive-publishers` yang sering tidak terpasang.
   - *Solusi:* Gunakan `\bibliographystyle{unsrt}` bawaan TeX Live. Format sitasi numerik urut kemunculan (`[1]`, `[2]`), identik dengan format panduan.
3. **Kompilasi Otomatis:**
   Gunakan `latexmk -pdf -interaction=nonstopmode main.tex` agar otomatis menjalankan multi-pass pdflatex dan bibtex sampai referensi selesai.

## 5. Alur Preview Lintas Host (WSL ke Windows & Telegram)
- **Windows PC Preview:** File yang dikompilasi di WSL otomatis dapat diakses langsung di Windows melalui path network native:
  `\\wsl.localhost\Ubuntu\<path-ke-project>\main.pdf`
  Buka dengan SumatraPDF / Edge / Chrome. Tidak perlu membuat port tunnel atau server HTTP lokal.
- **Telegram Native Delivery:** Salin file PDF hasil compile ke cache VM `~/.hermes/cache/documents/<filename>.pdf` dan kirim menggunakan platform media syntax `MEDIA:/home/agentops/.hermes/cache/documents/<filename>.pdf`.
