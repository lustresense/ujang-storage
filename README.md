# Dadang (`@dadangsensebot`) — Personal & Project-Ops Agent

Branch `dadang` pada repo `lustresense/ujang-storage` berisi konfigurasi bersih **Dadang** (berjalan di Linux InstaBox VM), hasil pemisahan tanggung jawab dari **Ujang** (`@agentsensebot`, VM 111, branch `ujang-clean`).

> Branch `main` dan `backup/hermes-2026-12-19` tetap utuh sebagai arsip dan tidak dimodifikasi.

## Pembagian Tugas
- **Dadang (`dadang`)**: Notion task reminders, morning/evening briefing di grup Telegram Reminders (`-1004421355449`, topic `5`/`6`/`7`), laporan progres PA & dokumen akademik, serta `workrush` Layer 1 (Linux).
- **Ujang (`ujang-clean`)**: implementasi kode, audit/QA, `delegate_task` orchestration, SSH LAN ke WSL, dan penjagaan server VM 111.

## Quickstart di InstaBox VM
1. Pull branch `dadang`:
   ```bash
   git fetch origin && git checkout dadang && git pull origin dadang
   ```
2. Jalankan bootstrap:
   ```bash
   bash BOOTSTRAP_DADANG.sh
   ```
3. Lengkapi `~/.hermes/.env` (lihat `.hermes/.env.example`, pastikan `TELEGRAM_GROUP_ALLOWED_CHATS="-1004421355449"`).
4. Restart service Hermes Dadang dan verifikasi cron + respon di grup Reminders.

Detail lengkap ada di [`DADANG_README.md`](DADANG_README.md).
