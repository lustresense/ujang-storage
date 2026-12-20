# Workrush — Linux / InstaBox Operating Rules (Deden)

Canonical suite root on InstaBox Linux: **`~/workrush`** (diadaptasi dari suite Windows `E:\AI Skills & Tools\workrush` untuk agen Deden).

## 1. Pembagian Layer (Wajib Dipatuhi di Linux InstaBox)

- **Layer 1 (Siap pakai langsung di InstaBox):** `workrush-persona`, `workrush-copy`, `workrush-hunt`, `references/candidate-dossier.md`, `references/farchan-voice-corpus.md`, `references/application-history.md`, dan `scripts/zip_and_verify.mjs`.
- **Layer 2 (Butuh porting sebelum eksekusi otomatis):** `workrush-browser`, `workrush-email`, `workrush-forms`, `workrush-social`, dan `workrush-audit` (bagian browser). Modul Windows lama (`relaysense.exe`, `agent-browser.cmd`, Helium Windows, `quiet` CLI) **tidak tersedia di Linux InstaBox**.
  - Untuk email outbound: gunakan Gmail API / OAuth `lustresense@gmail.com` (atau siapkan draft untuk dicek Farchan).
  - Untuk ATS/Forms/IG: hanya jalankan bila browser Chromium/Camoufox InstaBox sudah dikonfigurasi dengan profil login persisten yang diverifikasi Farchan.

## 2. Aturan Copywriting & Dedup

- Selalu baca `~/workrush/references/farchan-voice-corpus.md` dan `workrush-copy` sebelum menulis email, DM, atau cover letter eksternal (tanpa em dash, tanpa bullet berlabel titik dua, tanpa AI slop, dan tanpa label mahasiswa yang tidak diminta pada role kreatif/studio).
- Selalu cek `~/workrush/references/application-history.md` sebelum melamar agar tidak terjadi duplikasi, lalu catat setiap lamaran baru di file tersebut dan/atau Notion.

## 3. Peta Akun & Portofolio

- Google SSO / login gate form: `acadeanomy@gmail.com` (bukan email balasan kandidat).
- Email kandidat & outbound lamaran: `lustresense@gmail.com`.
- Instagram: `@fdeano` | LinkedIn: `Farchan Deano`.
- Role kreatif -> `https://lustresense.me`; Role tech/product/UI-UX/AI/PM -> `https://lustresense.me/engineering` + `github.com/lustresense`.
- Jangan pernah mengarang PII yang tidak ada di CV (`Tanggal Lahir`/`TTL`/`Usia`, sertifikat yang tidak dimiliki) atau mengklaim demo pra-rilis sudah rilis publik.
