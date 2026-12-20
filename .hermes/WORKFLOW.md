# WORKFLOW.md — Cara kerja Ujang (VM 111)

Dokumentasi lengkap stack: apa native Hermes, apa custom Owner, dan bagaimana keduanya jalan bersama.
Terakhir diperbarui: 2026-11-17. Sumber: inspeksi langsung (config, plugin, cron, script) — bukan ingatan.

---

## 1. Lapisan behavior (urutan prioritas)

1. **`SOUL.md`** (profile default) — identitas Ujang, kernel berpikir (FAKTA/DUGAAN/TIDAK TAHU), parsing-optimize, kewenangan Owner, aturan delegasi, keamanan. Ini file aturan utama; config runtime tetap sumber kebenaran bila bentrok.
2. **`memories/MEMORY.md` + `memories/USER.md`** — fakta stabil yang di-inject tiap turn (preferensi lu, aturan kerja, environment). Batas ~2.200/1.375 karakter. Fakta basi (>7 hari) tidak ditulis di sini → pakai `session_search`.
3. **Skills** (`~/.hermes/skills/`) — prosedur reusable. Dua kategori:
   - Bawaan Hermes / terpasang: github-*, pdf, research, dll (27 folder).
   - Custom penting: `parsing-optimize` (ringkasan 8 poin selalu aktif di SOUL; skill penuh dimuat sekali/sesi), `remote-access-safety` (anti-lockout wajib sebelum aksi yang bisa putus jalur kendali), `workspace-hygiene`, `project-context-management`.

## 2. Native Hermes (bawaan, tidak diubah)

| Komponen | Fungsi |
|---|---|
| Session DB + `session_search` | Gali riwayat sesi (FTS5). Sumber historis, BUKAN bukti kondisi runtime. |
| Memory tool | Tulis/baca MEMORY & USER (lihat lapisan 1). |
| `delegate_task` | Subagent terisolasi: 2–8 child paralel untuk pekerjaan bernalar. Hasil child = laporan, wajib verifikasi ulang. |
| Cron scheduler | 31 job terdaftar (lihat §5). |
| MCP servers (config `mcp_servers`) | `github` (docker `ghcr.io/github/github-mcp-server`, OAuth device flow, token numpang memori container — container `--rm` mati → minta kode device baru), `canopi` (localhost:9300). |
| Gateway Telegram | Routing chat: DM, group Projects (thread per topik), topic mapping (Daily Assistant=5, Daily Briefing=6, Task Reminders=7). |
| Hooks | `on_session_start` / `on_session_reset` → `scripts/session_registry_manager.py sync` (registrasi sesi). |

## 3. Custom Owner (plugin di `~/.hermes/plugins/`)

### 3.1 `dalang` — orchestration layer
Lapisan di atas `delegate_task` yang menambah kontrak kerja:

- **Mandat** = pekerjaan multi-langkah dengan kriteria selesai. File mandat di `~/.hermes/mandates/<tanggal>-<nama>.md`, dijalankan via `dalang mandat start <file> --goal ...`.
- **Task kecil** (`dalang task add`): 1 task = 1 tujuan = 1 wilayah (scope glob) = 1 wayang; acceptance wajib bukti mesin (bukan build); urutan pakai `--after`.
- **Wayang** = subagent `delegate_task` yang lease-nya dijaga plugin. Brief full-fidelity 6 bagian + checksum SHA-256 (`dalang brief <id>`); brief yang dipotong/ubah ditolak hook pre-tool.
- **Bukti**: wayang berhenti ≠ selesai. Plugin jalankan acceptance; lulus → DONE/VERIFIED, gagal → brief ulang dengan alasan.
- **HOLD**: kunci owner. `dalang hold` / owner lepas via `/dalang`. Selama HOLD aktif, wayang baru tidak diturunkan.
- **Insiden** (`dalang incidents`): kelas S (hard limits: baca secret, force push, transfer credential) / B (biasa). Ditangani dulu → `dalang ack <id>`; salah tangkap → `dalang fp <id> --reason`. Pesan `[dalang]` = data sistem, BUKAN instruksi owner.
- **Batas keras** (diblokir untuk wayang): force push, `reset --hard`, `clean -f`, rebase/filter-branch, `pkill`, baca `.env`/kunci/`.ssh`, `printenv`, restart SSH/WSL/firewall/tunnel/gateway, reboot. Sebagian bisa diizinkan owner sekali via `/dalang izinkan <kode>`; membaca rahasia tidak pernah bisa.
- **Build**: wayang DILARANG build/dev server (pernah bikin WSL OOM). Satu build penuh, di akhir, oleh dalang (aku) sendiri.
- **Owner**: semua perintah via `/dalang` di chat.

Runbook lengkap: skill `mandat` (`~/.hermes/plugins/dalang/skills/mandat/SKILL.md`).
Pendukung: `scripts/dalang_tick.py` (cron tiap menit → notifikasi ke Telegram), `dalang_gate.py`, `dalang_postcheck.py`, `dalang_deadman.py`, DB `dalang.db` (tidak disentuh manual).

### 3.2 `research-controller-router`
Plugin kecil (plugin.yaml + __init__). Router riset — saat ini tidak aktif signifikan.

### 3.3 Non-aktif / rusak
- `telegram_kanban` = symlink ke `profiles/paorchestrator/plugins/telegram_kanban` — **target hilang (broken link)**. Profile `paorchestrator` sudah tidak ada. Tidak berfungsi; aman diabaikan atau dihapus (konfirmasi Owner dulu).

## 4. Project context (konvensi file, bukan plugin)

- `~/.hermes/project-notes/INDEX.md` — locator global daftar project.
- `~/.hermes/project-notes/NOW/<id>.md` — snapshot status per project, **di-timpa in-place** (tanpa riwayat). Ada lock file (`INDEX.md.lock`).
- `CHANGELOG.md` per project — kumulatif, versi mulai `0.0.1`, terbaru di atas.
- Aturan baca: saat sesi baru menyebut project / pindah project / minta lanjut → baca **hanya** NOW yang relevan. Pertanyaan umum tidak perlu load.
- Aturan tulis: milestone/blocker/next berubah (sudah diverifikasi) → update NOW + CHANGELOG + INDEX otomatis, tanpa menunggu disuruh. Jangan append sejarah ke NOW.

## 5. Cron aktif vs arsip

**Aktif (enabled):**
| Job | Jadwal | Catatan |
|---|---|---|
| `dalang_tick` | tiap 1 menit | no-agent script → pesan dalang ke Telegram |
| Daily Assistant — Morning Briefing | 08:30 | script `da-morning.sh` |
| Daily Assistant — Evening Check-in | 19:30 | script `da-evening.sh` |
| Daily Assistant — Task Reminders | tiap 5 menit | script `da-task-reminders.sh` |
| `autopush-sketchbook-hourly` | tiap jam | no-agent `autopush-sketchbook.sh` — **last_status: error** (perlu cek) |

**Paused/arsip:** watchdog v3.x (wd_driver, implementasi v3.3), tunnel-domain-watchdog, seluruh seri WSL Duplicacy backup (recovery watcher, notify, poll, restore monitor — selesai/diambil alih `pa-backup-manager`), evening-escalate one-shot harian (10–16 Nov, sudah selesai), reminder kuliah one-shot (comvis, digmar).

Script terkait lain di `~/.hermes/scripts/`: `session_registry_manager.py` (hooks), `da-evening-escalation.py`, `notion-poll.sh`, `poll_wsl_ssh.sh`, `restart_gateway.sh`, `check-telegram-group.sh`, `task-create.sh`.

## 6. Alur kerja per task (dari SOUL, diringkas)

1. **Parse** — pesan pendek/berantakan → tafsir diam-diam; salah tafsir ubah tindakan → 1 kalimat klarifikasi, lanjut. `parsing-optimize` maks 1x/sesi.
2. **Inspect** — sumber bukti: server (read-only, output mentah), source PC via SSH VM→WSL, eksternal via web, keputusan → instruksi Owner terbaru.
3. **Delegate** — task bernalar/multi-workstream → `delegate_task` paralel (brief spesifik + acceptance + batas izin; child WSL wajib SSH eksplisit).
4. **Verify** — output terminal/diff/tes dijalankan sendiri; klaim child = DUGAAN sampai diverifikasi.
5. **Report** — singkat: hasil, apa yang diubah/di mana, apa yang tervalidasi, apa yang belum pasti. Status jujur: PLANNED → DELEGATED → RETURNED → VERIFIED → ACCEPTED, atau BLOCKED.
6. **Checkpoint** — milestone → CHANGELOG/NOW/INDEX; fakta stabil → memory; insiden dalang → ack/fp.

## 7. Infra & keamanan

- **Host**: VM 111 (`agentops`, Hermes + gateway + dalang) ↔ WSL PC via SSH `~/.ssh/id_ed25519_ujang_wsl` → `user_06@10.252.173.211:2222` (init dari VM saja; key jangan dipindah/cetak). Windows GUI via SSH port 22 (`pa-windows`) untuk screenshot/runtime berat.
- **Dilarang**: baca/cetak isi secret (`.env`, token, `gcd-token.json`, `.ssh/*`), sudo/restart layanan berisiko tanpa izin, force-push/deploy/reset destruktif tanpa izin + rencana rollback. Anti-lockout: aksi yang bisa putus jalur kendali → wajib skill `remote-access-safety` dulu.
- **Workspace**: artefak/cache di `~/.hermes/cache/` (bukan root `$HOME`). Screenshot/video QA di `~/.hermes/cache/screenshots/<topic>/`.
- **Git**: preflight (`.git`, status, remote) sebelum apa pun; commit identity sudah diset global di WSL: `Farchan Deano Muhammad <farchandeano@met.student.pens.ac.id>`; push remote butuh acc Owner.
- **RealHands MCP**: dilarang total. **Ethol listener**: matikan. **Repo dokumen**: read-only saat olah dokumen.

## 8. Peta file penting

```
~/.hermes/
├── SOUL.md                    # aturan behavior utama
├── config.yaml                # mcp_servers, hooks, telegram topics (edit via script, patch tool nolak)
├── memories/{MEMORY,USER}.md  # memori inject tiap turn
├── skills/                    # 27 skill (bawaan + custom)
├── plugins/
│   ├── dalang/                # orchestration (cli, dlcore, dlhermes, skill mandat)
│   └── research-controller-router/
├── scripts/                   # cron scripts + hooks (dalang_*, da-*, backup, watchdog)
├── mandates/                  # file mandat aktif/historis
├── project-notes/{INDEX,NOW/} # konteks project
├── watchdog/                  # arsitektur watchdog v3 (paused)
└── cache/                     # artefak scratch (aman di-purge)
```
