# DADANG_README.md — Panduan Setup & Operasi Dadang (`@dadangsensebot`)

Dokumen ini menjadi panduan utama untuk menjalankan **Dadang** di **Linux InstaBox VM** dari branch `dadang`.

## 1. Cakupan Skills (20 Skills) & Scripts (8 Scripts)
- **Reminder & Notion (8 skills)**: `productivity/daily-assistant`, `productivity/daily-assistant-cron`, `productivity/notion`, `productivity/notion-database-operations`, `productivity/notion-task-automation`, `productivity/notion-telegram-tasks`, `operations/reminder-scheduling-ux`, `devops/cron-polling-notifications`.
- **Laporan, Akademik & Konteks PA (8 skills)**: `productivity/laporan-progres`, `productivity/google-workspace`, `productivity/academic-report-writing`, `productivity/academic-demo-readiness`, `productivity/course-learning-copilot`, `productivity/project-context-management`, `productivity/project-documentation`, `creative/humanizer`.
- **Karier / Workrush Layer 1 Linux (4 skills)**: `career/workrush`, `career/workrush-copy`, `career/workrush-persona`, `career/workrush-hunt`.
- **Scripts (8)**: `da-morning.sh`, `da-evening.sh`, `da-evening-escalation.py`, `da-task-action.py`, `da-task-reminders.sh`, `notion-poll.sh`, `task-create.sh`, `reminder_freelance_tree.sh`.

## 2. Konfigurasi Telegram Reminders
- `chat_id`: `-1004421355449`
- `Daily Assistant` (`message_thread_id`): `5`
- `Daily Briefing` (`message_thread_id`): `6`
- `Reminder` (`message_thread_id`): `7`
- `TELEGRAM_GROUP_ALLOWED_CHATS="-1004421355449"`
- Pastikan `@dadangsensebot` sudah di-invite ke grup Reminders sebagai admin (agar bisa kirim pesan ke topic & menerima callback tombol `OK`), sementara Ujang (`@agentsensebot`) sudah dihapus dari grup ini.

## 3. Langkah Bootstrap di InstaBox
```bash
git checkout dadang && git pull origin dadang
bash BOOTSTRAP_DADANG.sh
```
Script `BOOTSTRAP_DADANG.sh` akan:
1. Mem-backup `~/.hermes` lama ke `~/.hermes-backup-<timestamp>` jika ada.
2. Menyalin `SOUL.md`, `memories/USER.md`, `memories/MEMORY.md`, 20 skills, dan 8 scripts ke `~/.hermes/`.
3. Menyalin `.hermes/config.dadang.yaml` ke `~/.hermes/config.yaml` (jika belum ada, atau sebagai referensi).
4. Menyesuaikan path hardcoded `/home/agentops` di script menjadi `$HOME` user Linux saat ini.

## 4. Verifikasi Pasca-Setup
- Cek `~/.hermes/.env` sudah terisi token bot Dadang, Notion API key, dan `TELEGRAM_GROUP_ALLOWED_CHATS="-1004421355449"`.
- Cek ukuran memori Hermes: `USER.md` <= 1.375 karakter, `MEMORY.md` <= 2.200 karakter.
- Restart Hermes gateway Dadang, lalu uji ping di topic `Daily Assistant` (`5`) dan cek jadwal cron morning briefing `08:30 WIB`.
