# Linux / InstaBox File System Map (Deden)

Peta path kanonik untuk Deden di VM Linux InstaBox (pengganti `device-files-map.md` Windows).

## 1. Dokumen Karier & Workspace Workrush

| Keperluan | Path Kanonik di InstaBox | Catatan |
|---|---|---|
| **Root Workrush** | `~/workrush/` | Berisi `rules/`, `references/`, `skills/`, `scripts/`, `assets/`, `history/`. |
| **Default CV PDF** | `~/workrush/assets/2026 Q3 Simple - Farchan Deano.pdf` | Upload manual dari lokal; read-only, jangan diubah. Tidak mencantumkan tanggal lahir/TTL. |
| **Riwayat Lamaran** | `~/workrush/references/application-history.md` | Sumber dedup wajib sebelum hunting/apply baru. |
| **Profil & Voice** | `~/workrush/references/candidate-dossier.md` & `farchan-voice-corpus.md` | Rujukan utama drafting copy & jawaban form. |
| **Bukti & Arsip** | `~/workrush/history/` | Tempat menyimpan screenshot/ZIP bukti lamaran (`scripts/zip_and_verify.mjs`). |
| **Hermes Deden** | `~/.hermes/` | Berisi `SOUL.md`, `skills/`, `scripts/`, `cron/`, `memories/`. |

## 2. Peta Akun

- **Google SSO / Form Auth:** `acadeanomy@gmail.com`
- **Email Kandidat & Outbound:** `lustresense@gmail.com`
- **Instagram:** `@fdeano`
- **LinkedIn:** `Farchan Deano` (`linkedin.com/in/farchandeano/`)

## 3. Batas Keamanan & Kredensial (OFF-LIMITS)

Jangan pernah membaca, mencetak, mengunggah ke GitHub, atau mengirim file kredensial, password export, token PAT, KTP/dokumen identitas, atau private key apa pun tanpa perintah eksplisit dari Farchan. Simpan token bot Telegram Deden dan Notion hanya di `~/.hermes/.env` (terisolasi dari repo Git).
