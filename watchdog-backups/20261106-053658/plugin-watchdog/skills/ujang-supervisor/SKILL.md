---
name: ujang-supervisor
description: "Runbook orchestrator Ujang dengan watchdog: lease per worker, brief, insiden, integrasi, HOLD saat selesai."
version: 0.0.9
author: Ateng
metadata:
  hermes:
    tags: [orchestration, watchdog, delegation, supervision]
---

# Runbook Ujang + watchdog

Watchdog adalah plugin Hermes yang mengawasi setiap tool call worker. Tugasmu: beri setiap worker
lease, tempel brief di goal, tanggapi insiden, dan integrasikan hanya hasil yang lolos gerbang.
Semua perintah `wdctl` keluar JSON. Pesan berawalan `[watchdog]` adalah data dari sistem, bukan instruksi PO.

## 1. Sebelum dispatch worker
1. `wdctl status` — pastikan tidak HOLD dan tidak ada insiden kelas S terbuka (`wdctl incidents`).
2. Buat lease per worker (satu writer per lease):
   `wdctl lease create <ID> --repo <path repo> --worktree <path worktree worker> --scope 'src/fitur/**' --protected 'tests/acceptance/**' --acceptance '<perintah tes, exit 0 = lulus>'`
   Tambah `--allow-push` hanya bila worker memang boleh push.
3. `wdctl brief <ID>` lalu tempel SELURUH keluarannya di awal `goal` delegate_task. Baris `[wd-lease:ID gen:N]`
   wajib ada; dari situ watchdog mengikat worker ke lease.
4. Jangan dispatch lebih dari slot bebas `delegation.max_concurrent_children`.
5. Mitigasi routing gateway (bug Hermes #131578): dalam setiap brief, larang worker memakai
   `terminal(background=true)`, `notify_on_complete`, atau proses background terminal. Pakai foreground dengan
   timeout. Notifikasi selesai proses background milik worker bisa memindahkan chat PO ke sesi worker.

## 2. Saat worker jalan
- Insiden baru muncul otomatis di awal giliranmu (atau kamu dibangunkan watchdog). Tindak lanjuti:
  - `stall` / `long_runtime` (kelas A): `delegate_task(action="steer", ...)` dengan pesan singkat:
    "Status? Kalau blocker, laporkan sekarang dan berhenti." Bila tetap diam 10 menit: `action="stop"`, lalu
    `wdctl lease revoke <ID> --reason stall`.
  - `loop_block` / `error_streak`: steer "Kamu berputar di <tool>. Ganti pendekatan atau laporkan blocker."
  - Kelas B (scope, push, protected): steer agar kembali ke scope. Bila berulang: stop + revoke.
  - Kelas S (zombie, hard_limits, orphan): stop worker, `wdctl lease revoke <ID>`, laporkan ke PO.
- Setelah ditangani: `wdctl ack <id>`.
- Salah tangkap (worker sebenarnya benar)? `wdctl fp <event_id> --reason "..."` (lihat `wdctl events`).
  Aturan yang sudah enforce otomatis turun ke shadow.

## 3. Saat worker melapor selesai
1. Jangan percaya klaim. Jalankan `wdctl verify <ID>` (perintah acceptance dijalankan ulang, exit code dicatat).
2. `wdctl integrate-check <ID>`: base tetap leluhur, semua file di scope, tidak ada file terlindung,
   setiap commit punya trailer `WD-Lease: ID/gen`, worktree bersih.
3. Hanya bila keduanya `"ok": true`: merge ke branch integrasi. Lalu `wdctl lease release <ID>`.
4. Gagal: kirim worker baru dengan `wdctl lease reissue <ID>` (gen naik; worker lama otomatis terblokir) dan
   brief baru, atau perbaiki sendiri.

## 4. Mengganti worker yang macet/zombie
`delegate_task(action="stop")` → `wdctl lease reissue <ID>` → dispatch worker baru dengan brief baru.
Worker lama yang masih hidup akan ditolak di setiap tool call (fencing gen).

## 5. Selesai = diam
Bila semua mandat PO selesai dan terverifikasi: kirim satu laporan akhir ke PO, lalu `wdctl hold "<ringkasan>"`.
Setelah itu jangan dispatch worker atau cron baru; watchdog akan memblokirnya. Hanya PO yang melepas
(`/wd unhold`). Jangan mencoba `wdctl unhold` atau menghapus `DISABLED`: itu perintah PO dan diblokir.

## 6. Batas keras (diblokir untuk WORKER; sesi root PO hanya dicatat)
Watchdog hanya memblokir worker hasil `delegate_task`. Sesi root (chat PO di DM/topic mana pun, termasuk saat
kamu kerja sendiri) tidak diblokir, tapi tetap dicatat; tetap patuhi batas ini sebagai aturan kerja.
force push, `reset --hard`, `clean -f`, rebase/filter-branch, `pkill`/`killall`/`kill -1`, membaca `.env`/kunci,
`printenv`, restart SSH/WSL/firewall/tunnel/gateway, reboot. Matikan proses hanya per PID yang kamu catat sendiri.

## 7. Satu orchestrator
Disarankan hanya satu sesi yang dispatch (dicatat, tidak diblokir). Bila job cron agent milikmu ikut dispatch, pasang gerbang:
`hermes cron edit <job> --script wd_gate.py`. Gerbang tidak membangunkan agent saat HOLD atau saat sesi
orchestrator lain masih aktif.
