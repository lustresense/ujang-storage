# Deden — Hermes Personal & Project-Ops Agent (Linux InstaBox)

Branch `deden` di `lustresense/ujang-storage` berisi paket native siap pakai untuk **Deden** di VM Linux InstaBox:
- **Native Hermes Configs** langsung di `.hermes/`:
  - `.hermes/SOUL.md` (identitas Deden, relasi partner satu tim dengan Ujang, 7 poin Kernel Berpikir, tanpa blok `PARSING OPTIMIZE`)
  - `.hermes/memories/USER.md` (profil Farchan, 1.117 / 1.375 karakter)
  - `.hermes/memories/MEMORY.md` (memori operasional Deden & konteks PA, 1.651 / 2.200 karakter)
  - `.hermes/.env.example` (template variabel Telegram, Notion, LLM, Google Workspace — nol secret)
  - `.hermes/config.deden.yaml` (preset `config.yaml` bawaan Hermes dengan timezone `Asia/Jakarta`, Telegram, memory, cron)
- **Skills Deden** di `.hermes/skills/`:
  - **Reminder & Notion (8):** `daily-assistant`, `daily-assistant-cron`, `notion`, `notion-database-operations`, `notion-task-automation`, `notion-telegram-tasks`, `reminder-scheduling-ux`, `cron-polling-notifications`
  - **Laporan & Akademis (8):** `laporan-progres`, `google-workspace`, `academic-report-writing`, `academic-demo-readiness`, `course-learning-copilot`, `project-context-management`, `project-documentation`, `humanizer`
  - **Career / Workrush Layer 1 (4):** `.hermes/skills/career/workrush`, `workrush-copy`, `workrush-persona`, `workrush-hunt`
- **Workrush Assets & References** di `workrush/`: `candidate-dossier.md`, `farchan-voice-corpus.md`, `application-history.md`, `device-files-map.md`, `rules/AGENTS.md`, `scripts/zip_and_verify.mjs`.

## Quick Setup di VM InstaBox (Setelah Cutover Ujang)

```bash
git clone --branch deden --single-branch --depth 1 git@github.com:lustresense/ujang-storage.git ~/deden-repo
cd ~/deden-repo
bash BOOTSTRAP_DEDEN.sh
```

Yang dilakukan `BOOTSTRAP_DEDEN.sh` secara otomatis:
1. Menyalin `SOUL.md`, `memories/USER.md`, `memories/MEMORY.md`, `.env.example`, `config.deden.yaml` (dan membuat `config.yaml` jika belum ada).
2. Menyalin 20 skill Deden (8 Reminder/Notion + 8 Laporan/Akademis + 4 Workrush Layer 1) dan 8 script `da-*`/`notion-*`.
3. Memfilter `cron/jobs.json` (hanya job Deden/Notion/DA/Laporan, semua `enabled: false` untuk keamanan startup).
4. **Auto-rewrite path `/home/agentops/.hermes` -> `$HOME/.hermes`** (dan `/home/agentops` -> `$HOME`) pada semua script, skill, dan `cron/jobs.json` yang disalin.
5. **Tidak menyalin** `channel_directory.json`, `gateway_state.json`, `project-notes/` basi, `state.db` 1,4 GB, `.fire-*.lock`, maupun seluruh file server/coding milik Ujang.

## Langkah Akhir Setelah Bootstrap
1. `cp ~/.hermes/.env.example ~/.hermes/.env && chmod 600 ~/.hermes/.env` lalu isi token bot Telegram Deden, `TELEGRAM_ALLOWED_USERS`, `TELEGRAM_HOME_CHANNEL` (ID numerik Telegram), `NOTION_API_KEY`, dan API key LLM.
2. Klik `/start` ke bot Deden di Telegram (dan matikan Group Privacy di `@BotFather` jika dipakai di grup).
3. Upload CV ke `~/workrush/assets/2026 Q3 Simple - Farchan Deano.pdf` dan otorisasi Google Workspace lokal (atau copy token via SCP) untuk `laporan-progres`.
4. Tes dry-run `bash ~/.hermes/scripts/notion-poll.sh` dan `bash ~/.hermes/scripts/da-morning.sh`, lalu ubah `enabled: true` di `~/.hermes/cron/jobs.json` dan jalankan `hermes gateway`.
