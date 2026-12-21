# Ujang Cleanup Pack (VM 111 — Split ke Dadang)

Branch `ujang-clean` berisi paket pembersihan untuk **Ujang di VM 111** agar fokus penuh pada implementasi kode, audit/QA, `delegate_task`, dan penjaga server — sambil memindahkan seluruh urusan reminder, Notion, briefing harian, laporan progres/akademis, dan `workrush` ke **Dadang (InstaBox)**.

## Cara Eksekusi Aman di VM 111 (Jalankan SEBELUM Mengaktifkan Cron Dadang)

```bash
git clone --branch ujang-clean --single-branch --depth 1 git@github.com:lustresense/ujang-storage.git ~/ujang-clean-repo
cd ~/ujang-clean-repo

# 1. Hentikan gateway sementara agar state.db tidak sedang di-lock
XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user stop hermes-gateway

# 2. Backup + terapkan SOUL/USER/MEMORY baru + hapus skill/script/cron reminder & cache prompt
bash CLEANUP_UJANG.sh

# 3. Cek dulu berapa baris reminder/Notion yang akan dihapus dari state.db (dry-run)
python3 purge_ujang_reminders_db.py --dry-run

# 4. Kalau angkanya masuk akal, eksekusi purge + rebuild FTS5 + VACUUM
python3 purge_ujang_reminders_db.py --execute

# 5. Nyalakan ulang gateway dan cek status
XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user start hermes-gateway
XDG_RUNTIME_DIR=/run/user/$(id -u) systemctl --user status hermes-gateway --no-pager
```

Semua file asli (`SOUL.md`, `USER.md`, `MEMORY.md`, `cron/jobs.json`, dan `state.db`) otomatis di-backup ke `~/.hermes/backups/pre-dadang-split-<timestamp>/` sebelum diubah.
