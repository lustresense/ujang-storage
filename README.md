# Deden (`deden`) — Hermes Personal, Project-Ops & Workrush Agent (InstaBox)

Branch ini adalah source-of-truth untuk **Deden** di VM Linux InstaBox (`Asia/Jakarta`, UTC+7). Deden menangani produktivitas harian, reminder Notion, briefing pagi/malam, laporan progres & akademis PA (`Sketchbook Universe`), dan career/job-apply (`workrush` Layer 1), berpartner dengan **Ujang** (`ujang-clean`, VM 111) yang fokus pada kode, QA, dan server.

## Struktur Utama
```text
.
├── .hermes/
│   ├── SOUL.md                  # Identitas Deden + relasi partner satu tim dengan Ujang
│   ├── .env.example             # Template token Telegram, Notion, LLM, Google Workspace (nol secret)
│   ├── config.deden.yaml        # Preset config.yaml bawaan Hermes (Asia/Jakarta, Telegram, memory, cron)
│   ├── memories/
│   │   ├── USER.md              # Profil Farchan (1.117 / 1.375 karakter)
│   │   └── MEMORY.md            # Memori operasional Deden & PA (1.651 / 2.200 karakter)
│   ├── skills/
│   │   ├── career/              # 4 skill workrush Layer 1 (workrush, copy, persona, hunt)
│   │   ├── productivity/        # 8 skill Notion/DA + 7 skill Laporan/Akademis/Konteks
│   │   ├── operations/          # reminder-scheduling-ux
│   │   ├── devops/              # cron-polling-notifications
│   │   └── creative/            # humanizer
│   ├── scripts/                 # 8 script da-* & notion-*
│   └── cron/jobs.json           # Filtered cron jobs (enabled: false sampai .env siap)
├── workrush/                    # References (dossier, voice corpus, history), rules, zip_and_verify.mjs
├── BOOTSTRAP_DEDEN.sh           # Install & auto-rewrite /home/agentops -> $HOME ke ~/.hermes & ~/workrush
├── PRUNE_DEDEN_REPO.sh          # Hapus folder/file sisa Ujang dari git tree branch deden dalam 1 commit
└── DEDEN_README.md              # Detail teknis lengkap
```

## 1. Bersihkan Git Tree Branch Ini (Opsional, 1x Jalan di Lokal/VM)
Karena branch ini awalnya di-fork dari snapshot backup Ujang, jalankan sekali agar direktori `.hermes/` di GitHub bersih 100% hanya berisi file milik Deden dalam 1 commit:

```bash
git clone --branch deden --single-branch git@github.com:lustresense/ujang-storage.git ~/deden-repo
cd ~/deden-repo
bash PRUNE_DEDEN_REPO.sh
git push origin deden
```

## 2. Bootstrap ke VM InstaBox
```bash
cd ~/deden-repo
bash BOOTSTRAP_DEDEN.sh
cp ~/.hermes/.env.example ~/.hermes/.env && chmod 600 ~/.hermes/.env
```
Isi token di `~/.hermes/.env`, klik `/start` ke bot Deden di Telegram, upload CV ke `~/workrush/assets/2026 Q3 Simple - Farchan Deano.pdf`, login OAuth Google Workspace lokal, tes dry-run `notion-poll.sh` & `da-morning.sh`, lalu ubah `enabled: true` di `~/.hermes/cron/jobs.json` dan jalankan `hermes gateway`.
