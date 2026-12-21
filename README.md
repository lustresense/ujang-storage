# Ujang (`ujang-clean`) — Hermes Technical & Server Agent (VM 111)

Branch ini adalah source-of-truth bersih untuk **Ujang** (`@agentsensebot`, VM 111) yang fokus pada implementasi kode, audit/QA, orkestrasi `delegate_task`, SSH LAN ke WSL, dan penjaga server. Seluruh urusan personal reminder, Notion, briefing harian, laporan progres/akademis, dan `workrush` sudah dipindah ke branch [`dadang`](https://github.com/lustresense/ujang-storage/tree/dadang).

## Struktur Utama
```text
.
├── .hermes/
│   ├── SOUL.md                  # Identitas Ujang + relasi partner satu tim dengan Dadang
│   ├── memories/
│   │   ├── USER.md              # Preferensi teknis Owner (1.057 / 1.375 karakter)
│   │   └── MEMORY.md            # Memori operasional VM 111 & WSL (2.121 / 2.200 karakter)
│   ├── skills/                  # Skill engineering, DevOps, QA, server (tanpa skill Dadang)
│   ├── scripts/                 # Script server/VM (tanpa da-*/notion-*)
│   ├── dalang/ kanban/ watchdog/# Orkestrasi & penjaga server VM 111
│   └── project-notes/           # INDEX.md & NOW/<id>.md proyek aktif
├── CLEANUP_UJANG.sh             # Backup + terapkan 3 .md baru + hapus skill/script/cron Dadang di VM 111
├── purge_ujang_reminders_db.py  # Purge riwayat obrolan reminder/Notion dari state.db + rebuild FTS5
├── PRUNE_UJANG_REPO.sh          # Hapus sisa folder skill & file lock/cache dari git tree repo ini (1 commit)
└── UJANG_CLEANUP_README.md      # Panduan lengkap cutover VM 111
```

## Terapkan & Sync ke VM 111 Ujang
```bash
git clone --branch ujang-clean --single-branch --depth 1 git@github.com:lustresense/ujang-storage.git ~/ujang-clean-repo
cd ~/ujang-clean-repo
XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user stop hermes-gateway
bash CLEANUP_UJANG.sh
python3 purge_ujang_reminders_db.py --dry-run
python3 purge_ujang_reminders_db.py --execute
XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user start hermes-gateway
```
