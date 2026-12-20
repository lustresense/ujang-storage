# Deden (Instabox Personal Assistant & Project Ops)

Branch `deden` disiapkan sebagai sumber tunggal untuk VM baru Deden (InstaBox / Linux). Branch ini dibuat dari snapshot `backup/hermes-2026-12-19` agar seluruh skrip dan skill Notion, Daily Assistant, Reminder, serta Laporan tetap utuh, lalu ditambah paket `workrush` versi Linux dan skrip bootstrap bersih.

## Batas Peran (Deden vs Ujang)

- **Deden (VM baru / InstaBox):** asisten pribadi, reminder & sinkronisasi Notion (`daily-assistant`, `notion-*`), laporan progres & akademik (`laporan-progres`, `google-workspace`, `academic-*`), serta career & job-hunt (`workrush`).
- **Ujang (VPS server):** implementasi kode, QA/testing, orchestrator (`dalang`, `kanban`), dan penjaga server (`watchdog`, tunnel, deploy). Tidak lagi memegang reminder task atau Notion harian.

## Cara Setup di VM InstaBox Baru

1. Clone khusus branch `deden`:
   ```bash
   git clone --branch deden --single-branch --depth 1 https://github.com/lustresense/ujang-storage.git ~/deden-source
   cd ~/deden-source
   ```

2. Jalankan bootstrap untuk merakit `~/.hermes` dan `~/workrush` yang bersih khusus Deden (tanpa membawa `dalang`, `watchdog`, `kanban`, `software-development`, atau ratusan `.fire-*.lock` milik Ujang):
   ```bash
   bash BOOTSTRAP_DEDEN.sh
   ```

3. Isi kredensial baru di `~/.hermes/.env` (jangan pernah commit ke GitHub):
   - Token Bot Telegram **Deden** (bot baru, terpisah dari Ujang)
   - `NOTION_API_KEY` / token integrasi Notion + database ID yang sesuai
   - API key model LLM yang dipakai Deden

4. Taruh salinan CV PDF di:
   ```text
   ~/workrush/assets/2026 Q3 Simple - Farchan Deano.pdf
   ```

5. Uji skrip Daily Assistant sebelum menyalakan cron:
   ```bash
   python3 ~/.hermes/skills/productivity/daily-assistant/scripts/test_da_run.py
   python3 ~/.hermes/skills/productivity/daily-assistant/scripts/test_task_reminders.py
   ```

6. Periksa `~/.hermes/cron/jobs.json` (hasil filter otomatis dari backup Ujang, hanya berisi job reminder/Notion/laporan). Pastikan VM InstaBox berjalan **always-on** (atau punya pemicu eksternal) sebelum mengaktifkan cron agar jadwal tidak terhenti saat idle.
