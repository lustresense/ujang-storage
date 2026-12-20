# PENS Paper Template & Workflow (IEEE Transactions / SINTA / Scopus Q1)

Panduan penyusunan dan kompilasi naskah paper ilmiah internasional bereputasi (standar IEEE Transactions / Scopus Q1 / SINTA 1) berbasis proyek akhir rekayasa perangkat lunak dan NUI.

## 1. Standar Format & Tipografi IEEE
- **Kelas Dokumen:** `\documentclass[journal,compsoc]{IEEEtran}` (format resmi IEEE Computer Society).
- **Format:** Dua kolom (*two-column*), font Palatino/Times 10 pt padat, margin standar letter/A4.
- **Paket Esensial:** `amsmath, amssymb, graphicx, textcomp, xcolor, booktabs, tabularx, array, cite, url, hyperref`.

## 2. Dependensi Standalone Tanpa Sudo (`IEEEtran.cls` & `IEEEtran.bst`)
Pada lingkungan Debian/Ubuntu yang tidak memiliki paket lengkap `texlive-publishers`, instalasi manual via `apt` membutuhkan sudo. Solusi mandiri:
- Unduh `IEEEtran.cls` langsung ke direktori proyek dari mirror CTAN:
  ```bash
  curl -fsSL "https://mirrors.ctan.org/macros/latex/contrib/IEEEtran/IEEEtran.cls" -o IEEEtran.cls
  ```
- Unduh `IEEEtran.bst` untuk format sitasi numerik resmi IEEE:
  ```bash
  curl -fsSL "https://mirrors.ctan.org/macros/latex/contrib/IEEEtran/bibtex/IEEEtran.bst" -o IEEEtran.bst
  ```
- Kompilasi otomatis dengan BibTeX:
  ```bash
  latexmk -pdf -interaction=nonstopmode paper_main.tex
  ```

## 3. Aturan Penulisan Ilmiah Anti-Slop (Scopus Q1 / SINTA 1)
- **Larangan Kosakata Klise AI:** Dilarang menggunakan *delve, testament, seamless, revolutionary, game-changer, unlock, elevate, empower, robust, landscape*.
- **Larangan Inflasi Signifikansi:** Hindari klaim kosong seperti *marking a pivotal moment, ushering in a new era of*.
- **Larangan Tanda Pisah Em-Dash:** Jangan menggunakan em-dash (`—`). Gunakan tanda koma, titik dua, tanda kurung, atau klausa majemuk baku.
- **Aktor Eksplisit:** Hindari kalimat pasif tanpa aktor (*actorless passive*). Sebutkan peneliti, sistem, atau partisipan secara aktif.
- **Karakter Khusus LaTeX:** Pastikan underscore pada nama variabel atau fungsi di-escape (`\texttt{window.\_\_skb*}`) agar tidak memicu error math mode.

## 4. Transformasi Judul & Kontribusi (Laporan Progres ke Paper Jurnal)
- **Laporan Vokasi:** Fokus pada implementasi teknis dan kepatuhan modul per bab.
- **Paper Jurnal:** Fokus pada novelty ilmiah dan pemecahan masalah empiris (misal: *Mitigating Automation Bias in Middle School AI Literacy Through Touchless Mid-Air Sketching and Scaffolded Human-in-the-Loop Interaction*).
- **Seksi Utama:**
  1. *Abstract & Index Terms:* Ringkasan masalah bias kognitif, solusi teknis NUI + HITL, dan bukti kuantitatif.
  2. *Section I (Introduction):* Urgensi literasi AI kritis pada siswa SMP dan keterbatasan *black-box playgrounds*.
  3. *Section II (System Architecture & Theoretical Framing):* Beban kognitif Sweller, Taksonomi Bloom, dan metafora perlengkapan alat tulis.
  4. *Section III (Engine Implementation & Mathematical Modeling):* Persamaan One Euro Filter, matriks transformasi shear sayap vertikal, dan latensi JumpAssist.
  5. *Section IV (Experimental Evaluation & Quality Assurance):* Matriks verifikasi 558 unit suite, zero type error, dan 19 E2E Playwright journey.
  6. *Section V (Discussion):* Analisis de-bias otomasi dan preservasi memori kerja visual.
  7. *Section VI (Conclusion & Future Work):* Ringkasan kontribusi dan rencana uji lapangan di sekolah mitra.
