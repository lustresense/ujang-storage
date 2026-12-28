# Changelog

## [0.0.16] - 2026-12-14
- **Zero SQLite (`state.json` Atomik), Auto-ON Boot, Forum Topic Project Binding, Inline UI, & Live Reasoning:**
  - **Hapus Total `modernc.org/sqlite`:** ganti `internal/state/sqlite.go` menjadi [internal/state/store.go](internal/state/store.go) (`state.json` atomik via temp+sync+chmod `0600`+rename) yang hanya menyimpan mapping chat/topik Telegram <-> conversation UUID AGY, model, folder project, preferensi reasoning, & anti-dobel; hapus `modernc.org/sqlite` dari `go.mod` sehingga ukuran binary menyusut dari ~18 MB menjadi **7.2-7.8 MB** (bundle zip `9.4M`).
  - **Auto-ON Boot & Sleep/Wake Hardening:** perbarui [install-windows.ps1](file:///home/agentops/.hermes/cache/agy-tg-laptop-v0.0.16/install-windows.ps1) agar mendaftarkan Scheduled Task `AgyTgLaptopServe` dengan trigger `-AtStartup` + `-AtLogOn` (`LogonType S4U` saat Admin untuk menyala sejak boot sebelum login Desktop, fallback `-AtLogOn` non-admin dan `Startup\agy-tg-serve.vbs`) plus explicit `USERPROFILE`/`HOME`; perbarui [install-linux.sh](file:///home/agentops/.hermes/cache/agy-tg-laptop-v0.0.16/install-linux.sh) (`loginctl enable-linger`) dan `Poller` ([poller.go](internal/telegram/poller.go) memanggil `CloseIdleConnections()` + cap backoff `15s`) agar tahan Sleep/Wake laptop.
  - **Forum Topic = Folder Project (`workDir` per Thread):** tambah [internal/router/projects.go](internal/router/projects.go), tangkap metadata `forum_topic_created` / `forum_topic_edited` di `telegram` (`Authorized` + `TopicTitle`), auto-bind folder project cocok dari `AGY_TG_PROJECTS_DIR` / direktori umum (`~/Projects`, `~/dev`, dll.), serta tambah `/project` (`/cd`) & tombol UI `📁 Project` agar `streamcli.Start` langsung berjalan di folder repo masing-masing topik.
  - **UI Telegram Nyaman Tanpa CLI:** tambah [internal/router/ui.go](internal/router/ui.go), [commands.go](internal/router/commands.go) (`DirectSlash` standalone untuk `/menu`, `/status`, `/project`, `/cd`, `/new`, `/stop`, `/sessions`, `/resume <nomor|uuid>`, `/model`, `/usage`, `/reasoning`, `/help` tanpa wajib prefix `/agy`), registrasi menu `/` via `SetMyCommands`, tombol inline interaktif (`agy:...`), dan tombol `[ 🛑 Stop ]` live pada `ProgressBubble` yang otomatis dibersihkan saat turn selesai.
  - **Live Reasoning + Pre-Tool Narration:** perbarui [internal/streamcli/parser.go](internal/streamcli/parser.go), [session.go](internal/streamcli/session.go), dan [transcript.go](internal/streamcli/transcript.go) untuk menangkap `thinking` / `thinking_delta`, narasi `agent_response` pra-tool (`🗣️ ...`), serta fallback `thinking_tokens` / `transcript_full.jsonl` (`💭 ...`) dan menampilkannya real-time in-place di `ProgressBubble` (`UpdateThinking`/`AddThinking`, bisa di-toggle via `/reasoning on|off`).
  - **Uji Lintas Platform Terukur:** `go vet` (Linux/Windows/Darwin + `-tags smoke`), `go test -count=1 -race` **11/11 package PASS** di VM111; **10/10 suite + `install-linux.sh`** PASS di WSL2 Ubuntu; **6/6 full Windows test binary** + `TestWindowsCmdStreamJSONAndKillTree` (`0.09s`) + `TestClassifyModelsAndCommands` + `install-windows.ps1` + `LockFileEx` PASS di Windows native (`pa-windows`, user berspasi `USER 06`). Bundel: `~/.hermes/cache/agy-tg-laptop-v0.0.16.zip` (`9.4M`, `7` file).

## [0.0.15] - 2026-12-14
- **Paritas Penuh Behavior Telegram VM 111 untuk Windows Native Standalone (`agy-tg serve`):**
  - **Windows `CREATE_NO_WINDOW` (`0x08000000`):** tambah `createNoWindow` di `internal/streamcli/proc_windows.go`, `internal/cron/proc_windows.go`, dan `internal/router/cmd_{unix,windows}.go` (`configureUtilCmd`) agar spawn `agy`, polling `/agy usage`, `/agy model list`, dan `taskkill` tidak pernah memunculkan kedipan jendela console hitam di desktop Windows.
  - **Auto Sticky ON & Parity Feedback:** tambah `AGY_TG_DEFAULT_ON` (`Config.DefaultStickyOn` + `Store.IsEnabledDefault` di `internal/state/sqlite.go`) agar DM/grup baru di laptop langsung masuk AGY tanpa perlu `/agy on` dulu, serta pesan balasan jelas saat `/agy off` tanpa Hermes dan indikator antrean `"⏳ Mengantre giliran AGY..."` di `internal/router/dispatcher.go`.
  - **Single-Instance Lock & Windows Hardening:** tambah `acquireServeLock` (`cmd/agy-tg/lock_{unix,windows}.go`, `LockFileEx` di Windows) untuk mencegah `409 Conflict` dari 2 instance paralel, strip UTF-8 BOM di `internal/config/dotenv.go`, deteksi path install standar Windows `agy` (`%USERPROFILE%\.local\bin`, `%LOCALAPPDATA%\Programs\Antigravity`, `%APPDATA%\npm\agy.cmd`) di `internal/config/config.go`, serta dukungan URI `MEDIA:file://C:\...` maupun `file:///C:/...` (+ `%20` unescape) dan `~\...` di `internal/telegram/media.go`.
  - **Uji Windows Native & WSL2 Nyata:** tambah [internal/streamcli/streamcli_windows_test.go](internal/streamcli/streamcli_windows_test.go) (`TestWindowsCmdStreamJSONAndKillTree`) untuk memverifikasi spawn `.cmd` wrapper berspasi, open-stdin `stream-json`, dan cleanup process tree `taskkill /T /F` di Windows (`pa-windows`), plus uji `telegram.test.exe`, `config/redact/fallback/hook/state.test.exe`, `install-windows.ps1`, `serve.lock` contention, dan `10/10` test package + `install-linux.sh` di WSL2 Ubuntu.
  - **Bundel Laptop `v0.0.15`:** perbarui `install-windows.ps1` (dukung path user berspasi, `AGY_TG_DEFAULT_ON=true`, Scheduled Task + fallback Startup `.vbs` non-admin), `install-linux.sh`, `README_FOR_AGY.md`, dan `.env.example` ke `~/.hermes/cache/agy-tg-laptop-v0.0.15.zip` (`29M`, `7` file: 4 skrip/panduan + `bin/{agy-tg-windows-amd64.exe,agy-tg-linux-amd64,agy-tg-darwin-arm64}`).

## [0.0.14] - 2026-12-14
- **Standalone `.env` Autoload + Bundel Zip Mandiri untuk Laptop (`Windows`, `Linux/WSL2`, `macOS`):**
  - Tambah [internal/config/dotenv.go](internal/config/dotenv.go) + unit test di `internal/config/config_test.go`: `agy-tg` otomatis memuat `.env` dari `AGY_TG_ENV_FILE`, `<folder_executable>/.env`, atau `~/.agy-tg/.env` tanpa menimpa env yang sudah diset oleh `systemd`/`OS`/`t.Setenv`, serta ekspansi `~/` & `~\` untuk `AGY_TG_RUNTIME_DIR`, `AGY_TG_CACHE_DIR`, `AGY_TG_DB_PATH`, `AGY_TG_SOCKET_PATH`, dan `AGY_ROUTER_BINARY`.
  - Siapkan paket siap pasang `~/.hermes/cache/agy-tg-laptop-v0.0.14.zip` (`15M`) berisi `bin/{agy-tg-windows-amd64.exe,agy-tg-linux-amd64,agy-tg-darwin-arm64}`, `README_FOR_AGY.md`, `install-windows.ps1` (Scheduled Task hidden autostart), `install-linux.sh` (`systemd --user` / `nohup`), dan `.env.example`.

## [0.0.13] - 2026-12-14
- **0% ACP di Seluruh Kode (`serve` & `serve-socket`) + Cross-Platform Windows Native:**
  1. **Hapus Total `internal/acp/`:**
     - Ekstrak `RedactSensitive`, `CleanSingleLine`, dan `CleanTailSingleLine` ke package baru `internal/redact/` (+ unit test `internal/redact/redact_test.go`), lalu hapus seluruh directory `internal/acp/` (`acp.SpawnAndOpen` / `agy acp --stdio` dihapus 100% dari repo, termasuk `tests/real_smoke_test.go`).
  2. **Migrasi Mode Standalone `agy-tg serve` ke Non-ACP `stream-json`:**
     - Perbarui `internal/router/dispatcher.go` dari `acp.Session` ke `internal/streamcli.Session` (`agy --dangerously-skip-permissions --input-format stream-json --output-format stream-json`), lengkap dengan FIFO queueing mid-turn, auto-retry jika `--conversation` stale, `onConvID` live persistence, stop race guard (`stopGen`), dan idle reaper.
     - Pindahkan & bagikan `LiveUsageManager` ke `internal/router/live_usage.go` sehingga mode standalone `agy-tg serve` (tanpa `hermes-gateway`) ikut mendukung `/agy usage` & `/agy usage off` realtime in-place bersama `serve-socket`.
     - Perbarui `internal/router/router_test.go` untuk memverifikasi jalur non-ACP `stream-json` + guard `"FORBIDDEN ACP INVOKED"`.
  3. **Dukungan Penuh Windows + Linux/macOS (`GOOS=windows` & `GOOS=linux`):**
     - Pisahkan syscall OS ke build tag `_unix.go` / `_windows.go`: process tree isolation/kill (`Setpgid`/`SIGKILL` vs `CREATE_NEW_PROCESS_GROUP`/`taskkill /T /F`) di `internal/streamcli/proc_{unix,windows}.go` dan `internal/cron/proc_{unix,windows}.go`, file lock (`Flock` vs `windows.LockFileEx`) di `internal/cron/lock_{unix,windows}.go`, serta `SO_PEERCRED` (`internal/socket/peercred_{linux,other}.go`).
     - Perbarui `internal/config/config.go` (`resolveHomeDir` pakai `USERPROFILE`/`os.UserHomeDir`, `resolveAgyBinary` auto-lookup `agy.exe`/`agy.cmd`/`agy` di `PATH`) dan `internal/telegram/media.go` (`filepath.IsAbs` + `~\...` Windows).
     - Tambah template [systemd/laptop.env.example](systemd/laptop.env.example) untuk deployment standalone di laptop/Windows tanpa Hermes, serta build terverifikasi `bin/agy-tg-linux-amd64` dan `bin/agy-tg-windows-amd64.exe` (`12 MB` static).

## [0.0.12] - 2026-12-12
- Fitur **Live Realtime `/agy usage`** **100% di Go (`agy-tg`)** tanpa menyentuh kode Python `plugins/agy-router/__init__.py`:
  - Tambah `internal/socket/live_usage.go` + integrasi di `internal/socket/server.go`: ketika `/agy usage` dijalankan di topic Telegram, `agy-tg` langsung mengirim bubble kuota memakai client Telegram HTTP native Go (`internal/telegram/client.go`) dan mengembalikan status `steered` senyap ke bridge socket (nol pesan ganda, nol edit Python).
  - Sinkronisasi **diff-only**: memeriksa kuota di server tiap `10 detik` (dijeda otomatis saat turn sedang streaming `step_update`, lalu langsung wake seketika di akhir turn) dan hanya memanggil `EditMessage` ke Telegram saat isi berubah (`% sisa`, `reset_time`, atau jam `HH:MM:SS WIB`) agar tetap aman di bawah batas ~20 edit/mnt Telegram.
  - Bubble lama di topic yang sama otomatis ditandai `⚪ Snapshot digantikan`; bubble live tersimpan di SQLite `kv` (`live_usage_targets_v1`) agar tetap tersambung lintas restart service; pesan yang dihapus manual di Telegram dibersihkan otomatis; idle > `30 menit` otomatis dijeda (`⏸ Live dijeda`), serta dibatasi sebelum batas edit Telegram 48 jam (`47j50m`).
  - Tambah sub-perintah **`/agy usage off`** di `internal/router/commands.go` untuk mematikan live update secara manual, dukungan field `"disabled": true` (tidak lagi tampil palsu `100% sisa` saat bucket dikunci limit mingguan) serta `FetchUsageRaw`/`FormatLiveUsageOutput`/`UsageFingerprint`/`FormatWIBClockSec` di `internal/router/usage.go` (menggunakan `*italic*` agar kompatibel dengan `MarkdownToHTML`), serta unit test baru di `internal/socket/live_usage_test.go` dan `internal/router/usage_test.go`.

## [0.0.11] - 2026-12-08
- Perbaikan UI `/agy usage` di `internal/router/usage.go` agar rapi dan mudah dibaca di Telegram (mirip Antigravity CLI):
  - Parse `command.data.groups` terstruktur dari `agy -p /usage --output-format json`.
  - Tampilkan bar visual `█░` 16-blok, angka eksplisit **`X% sisa (terpakai Y%)`** (hilangkan ambiguitas `remaining`), subtitle daftar model per grup, urutan **5-Jam** di atas **Mingguan**, serta konversi waktu reset ke **WIB (`Asia/Jakarta`) + countdown relatif** (`X jam Y mnt lagi`).
  - Hilangkan tampilan epoch `1970-01-01` untuk bucket yang masih 100% penuh (`Penuh (reset otomatis saat mulai dipakai)`).
  - Tambah unit test `internal/router/usage_test.go`.

## [0.0.10] - 2026-12-08
- Arsitektur Dual-Engine Non-ACP (`hermes-gateway` + `agy-tg serve-socket` + `/usr/local/bin/agy --input-format stream-json --output-format stream-json`):
  1. **Zero ACP (`internal/streamcli`):**
     - Tambah `internal/streamcli/{parser.go,session.go,streamcli_test.go}` yang menjalankan `/usr/local/bin/agy --dangerously-skip-permissions --input-format stream-json --output-format stream-json [--model <m>] [--conversation <id>]` secara persisten per topik (standby hangat di RAM, 0 detik cold-start untuk pesan lanjutan, auto-reap idle 30 menit).
     - Live 1-bubble tool progress dari NDJSON `step_update` (`ACTIVE`/`ERROR`) + redaksi secret (`acp.RedactSensitive`), FIFO queue otomatis saat user mengirim pesan susulan di tengah turn, dan cancel process-group `SIGKILL` bersih pada `/agy stop`.
  2. **Unix Socket Daemon (`internal/socket` & `agy-tg serve-socket`):**
     - Tambah `internal/socket/{server.go,server_test.go}` + subcommand `agy-tg serve-socket` (`SocketPath` di `internal/config/config.go`, mode `0600`, verifikasi `SO_PEERCRED` UID lokal).
     - Kompatibel 100% dengan plugin `hermes-gateway` (`~/.hermes/plugins/agy-router/__init__.py`) sehingga `hermes-gateway.service` menjadi satu-satunya poller Telegram (nol 409 Conflict) dan `/agy off` langsung kembali ke Hermes Ujang.
     - Dukungan penuh `/agy on|off|status|new|stop|sessions|resume|model|usage`, stale `--conversation` auto-retry ke sesi baru, dedup pesan SQLite, pencatatan `last_user_msg_ts`, dan `PruneOldRows(10000)`.
  3. **Hardening Plugin Hermes (`~/.hermes/plugins/agy-router/__init__.py`):**
     - Guard regex `_is_telegram_slash_cmd` agar pesan path Linux (`/home/...`) di sticky ON tidak di-drop ke Hermes.
     - Penanganan reply + `/agy stop` (dan subcommand kontrol lain) agar tidak terbungkus `[Replying to: ...]`.
     - Perluas `ALLOWED_ATTACH_EXTS` (`.docx`, `.pptx`, `.xlsx`, `.mp4`, `.mp3`, `.wav`, `.ogg`, `.html`, `.svg`, `.tar`, `.gz`), batas `50 MiB`, dan dukungan `MEDIA:~/...` / `file:///...`.
  4. **Migrasi Runtime & Penghapusan Router Rust Lama:**
     - Migrasi `sessions.sqlite` & `router.sock` ke `~/.hermes/agy-tg/runtime/` (`AGY_TG_RUNTIME_DIR`).
     - Hapus `~/.hermes/agy-telegram-router/` (`398 MB`) dan unit `agy-telegram-router.service` (arsip `Cargo.toml`+`src/` disimpan di `~/.hermes/cache/agy-telegram-arch/legacy-rust-src-backup.tar.gz`). `~/.hermes/hermes-agent/` dipertahankan aktif untuk gateway Telegram & `/agy off`.

## [0.0.9] - 2026-12-08
- Implementasi penuh seluruh 20 temuan audit forensik `AUDIT_NEON_v0.0.8.md` (`4 P0`, `8 P1`, `5 P2`, `3 P3`):
  1. **Critical Fixes (`C1`-`C4`):**
     - `internal/router/dispatcher.go`: Tambah `isTelegramSlashCommand` agar pesan yang diawali path Linux (`/home/...`, `/etc/...`) serta custom slash command (`/plan`, `/compact`) di sticky ON tidak di-drop diam-diam (`C1`).
     - `internal/router/dispatcher.go`: Pindahkan `removeRunningIfMatch` ke `defer waitTurn` dan jaga `d.isStreamCurrent` sebelum `store.Record` agar `/agy new`/`/agy resume` selama `bubble.Finalize` tidak ditimpa balik oleh sesi lama (`C2`).
     - `internal/telegram/poller.go`: Tambah flag `stopping` + `goWait` atomik di bawah `p.mu` sehingga `p.wg.Add(1)` tidak pernah balapan dengan `p.wg.Wait()` saat shutdown (`C3`).
     - `internal/router/dispatcher.go`: Satukan penghapusan `d.spawning[key]` dan pendaftaran `d.streams[key]` ke dalam satu critical section `d.mu` sehingga `/agy stop` tidak pernah melepas sesi baru yang hampir selesai spawn (`C4`).
  2. **High Fixes (`H1`-`H8`):**
     - `internal/acp/session.go`: Lindungi read/write `SessionID` dengan mutex via `s.ID()` (`H1`), bersihkan `supersededIDs <= completedRPC` saat turn aktif selesai agar progress bubble tidak pernah macet permanen (`H4`).
     - `internal/router/dispatcher.go` & `~/.hermes/scripts/da-evening-escalation.py`: Catat `last_user_msg_ts:<chat>:<thread>` hanya untuk balasan percakapan non-command dan kunci pengecekan eskalasi malam strict ke `last_user_msg_ts:-1004421355449:5` (`H2`).
     - `internal/cron/callback.go`: Selalu kirim `{"inline_keyboard":[]}` saat hasil callback kosong/`null` sehingga tombol tugas `✅ Selesai` bersih dari pesan Telegram (`H3`); tambah process-group `SIGKILL` (`H7`), `cappedBuffer` 512 KiB, redaksi secret, dan pemotongan UTF-8 rune-safe (`H8`).
     - `internal/router/dispatcher.go`: Caption `/agy` polos bersama lampiran media atau reply kini diproses sebagai `ActionPrompt` (`H5`).
     - `internal/cron/runner.go`, `da_run.py`, `da-task-action.py`: Hapus overwrite `lastMod`/`lastSize` di `persistJobCompletion` + bersihkan `jobSignatures` (`H6`); cek `returncode != 0` di `da_run.py` dan warning stderr di `da-task-action.py` (`H6`); tambah dukungan penuh `--repeat N` (`Repeat.Times`/`Completed`) dan process-group `SIGKILL` (`H7`).
     - `internal/telegram/client.go`: Tutup `*os.File` di dalam goroutine writer `sendDocumentOnce` dan sinkronkan `<-writerDone` sebelum return (`H8`).
  3. **Medium & Low Hardening (`M1`-`M5`, `L1`-`L3`):**
     - `SIGTERM` saat turn aktif mencatat status `"interrupted"` tanpa spam pesan putus ke Telegram (`M1`), dan `cmd/agy-tg/main.go` menunggu `runner.Wait(5s)` sebelum keluar (`M1`).
     - Tambah redaksi URL `/bot<id>:<token>` di `acp/redact.go`, redact+cap stderr cron & error `initialize` (`M2`), bounded `drainStderr` 64 KiB + retire `preToolIDs` saat barrier steer tutup + `markOnceMissed` + atomic `writeAtomicFile` heartbeat (`M3`).
     - Perketat `convertItalicsLine` agar tidak merusak glob (`*.go`, `*.md`, `src/*.go`), pertahankan indentasi code fence & reserve +4 rune di `SplitText`, serta antrean `topicQueue` non-blocking anti-HOL (`M4`).
     - Siapkan default `config.go` mengarah ke `~/.hermes/agy-tg/runtime` untuk instalasi bersih sambil menjaga kontinuitas DB legacy sampai migrasi DB eksplisit (`M5`), whitespace separator `/agy model\n...`/`resume\t...` & skip download reply media saat `/agy off` (`L1`), timeout `c.upload` pada `DownloadMedia` + bounded `runAgyBounded` + perbaikan lock `ProgressBubble.AddLine` + referensi `sessions.sqlite` di `session_start.go` (`L2`), dan `PruneOldRows(10000)` + unit test CLI `runCLI` (`L3`, coverage `cmd/agy-tg` `45.1%`).

## [0.0.8] - 2026-12-08
- Implementasi penuh seluruh 18 temuan audit `AUDIT_NEON_v0.0.7.md` (Fase 1-4):
  1. **Concurrency & ACP Safety (`P0-1`, `P0-2`, `P0-3`, `P1-2`, `P1-3`, `P1-4`):**
     - Tambah tracking `acquiring`/`spawning` + `TouchActivity()` di `internal/router/dispatcher.go` agar `ReapIdleSessions` tidak pernah mematikan sesi yang sedang diakuisisi.
     - Tambah `context.Context` ke `acp.SpawnAndOpen(ctx, ...)` dan koordinasi `topicGate` (`TryLock()` pada `new`/`resume`/`model`) serta cancel cepat spawn lewat `/agy stop` & `SIGTERM`.
     - Parse subcommand `/agy <cmd>` langsung dari teks/caption pesan utama sebelum prepending `[Replying to: ...]` atau unduhan media, sehingga me-reply pesan sambil mengetik `/agy stop` tidak pernah berubah menjadi steer LLM.
     - Tambah barrier `preDeltas`/`preProgress` + `retiredToolIDs` saat mid-turn steering (`Alt+M`), penanganan `EventServerRequest` (balas JSON-RPC `-32601`), capped stdout reader `8 MiB`, notifikasi `session/cancel` tanpa `id`, serta perbaikan `ErrTail()` (160 rune terakhir + redaksi secret).
  2. **Telegram Reliability, Media, Formatting, & Observability (`P1-1`, `P1-5`, `P1-6`, `P1-7`, `P2-1`, `P2-2`):**
     - Tambah `MediaGroupID` coalescer album di `internal/telegram/poller.go` + per-topic ordered ingress (`StartOrdered`, `IsFastStop`).
     - Tambah retry transient network/5xx di `postJSON` & `SendDocument`, fallback strip `message_thread_id` saat `400 message thread not found`, dan notifikasi chat bila `SendDocument` gagal.
     - Dukungan `MEDIA:~/...`, path berspasi, ekstensi `.docx`/`.xlsx`/`.pptx`/`.webm`/`.mp3`/`.ogg`/`.wav`/`.html`/`.svg`, serta log alasan penolakan.
     - Perbaikan lock order `ProgressBubble` (`sendMu -> mu`), update `p.shown` hanya saat HTTP sukses, timeout edit live `5s`, `SplitText` rune-index + HTML >4096 sub-split, dukungan `*italic*`/`~~strike~~`/`> blockquote`/4-backtick fence/URL ber-kurung di `MarkdownToHTML`, dan log terstruktur siklus `msg`/`acp`/`turn`/`fallback`/`cron`.
  3. **Cron Daily Assistant Parity, Fallback, & Security (`P0-4`, `P2-3`, `P2-4`, `P2-5`, `P2-6`, `P3-1`):**
     - Tambah live reload `jobs.json` (15s), dukungan penuh `schedule.kind == "once"` (eksekusi & atomic mark `completed` di bawah `.jobs.lock`), `deliver == "origin"`, per-job overlap guard, update `ticker_heartbeat`/`ticker_last_success`, capped stdout/stderr `512 KiB`, `SetEnv` anti-duplikat `HOME`/`HERMES_HOME`, dan subcommand `agy-tg cron create` (`internal/cron/create.go`).
     - Perbarui `da_run.py` & `da-task-action.py` agar memakai `agy-tg cron create`, catat `last_user_msg_ts` di `sessions.sqlite` `kv`, dan perbarui `da-evening-escalation.py` agar mengecek `sessions.sqlite` sebelum fallback `state.db`.
     - Perbaiki lost-update history & media notice di `fallback/ninerouter.go`, perluas `RedactSensitive` (JWT, Notion `ntn_`/`secret_`, `github_pat_`, `AKIA`, `ya29.`, URL `user:pass@`, quoted `'Bearer'`), perketat `ValidModelName` + validasi CLI, hint slash command di sticky ON, `StripBotMention` case-insensitive, pembersihan `cache/inbound/` >7 hari, `GOMEMLIMIT=128MiB` + `TimeoutStopSec=15s` di `systemd/agy-tg.service`, shutdown ordering di `cmd/agy-tg/main.go`, serta `cmd/agy-tg/main_test.go`.

## [0.0.7] - 2026-12-08
- Audit arsitektur ronde 6 (3 hardening akhir):
  1. Tambah idle ACP session reaper (`SessionIdleTTL` default 30 menit, env `AGY_TG_IDLE_TTL_MIN`) di `internal/acp/session.go` + `internal/router/dispatcher.go` + `cmd/agy-tg/main.go`: proses `agy acp --stdio` (~290 MB RSS/topic) yang menganggur >30 menit tanpa turn aktif otomatis dimatikan untuk menghemat RAM, dan turn berikutnya langsung `session/resume` mulus dari `sessions.sqlite`.
  2. Tambah validasi `taskID` anti-flag-injection (`!HasPrefix("-")`, no whitespace) di `internal/cron/callback.go`.
  3. Perbarui `HelpText` di `internal/router/commands.go` agar mencantumkan `/agy model list` dan alias baru (`neon`, `opus`, `sonnet`, `hydrogen`).

## [0.0.6] - 2026-12-08
- Tambah seluruh 20 alias model resmi `agy models` di `internal/router/models.go` (`neon`, `carbon`/`karbon`, `hydrogen`/`hidrogen`, `orchestrator`, `opus`/`claude opus`, `sonnet`/`claude sonnet`, `default`) + subcommand `/agy model list`.
- Tambah transport `tcp4`-first + fallback seed IPv4 Telegram (`149.154.167.220`, `149.154.166.110` dengan SNI `api.telegram.org` utuh) di `internal/telegram/client.go` karena IPv6 `api.telegram.org` di jaringan VM 111 terbukti blackholed.

## [0.0.5] - 2026-12-08
- Audit ronde 5 (4 celah runtime/UX ditutup + verifikasi `env -i` seluruh 5 script cron + `da-task-action.py` tanpa `hermes-agent/venv`):
  1. Reuse persistent `upload` HTTP client pada `telegram.Client` + `defer pr.Close()` di `sendDocumentOnce` agar tidak membocorkan pool transport tiap upload.
  2. Guard `p.closed` di dalam `ProgressBubble.flush` agar timer flush yang sempat terpicu tepat sebelum `Finalize()` tidak pernah mengirim indikator `"typing..."` susulan setelah jawaban akhir terkirim.
  3. Dukungan auto-kapitalisasi mobile pada subcommand `/agy` (`On`, `Off`, `Status`, `Stop`, `New`, `Model ...`, `Resume ...`) di `router/commands.go`.
  4. Pesan error eksplisit saat `session/resume` gagal pada sesi kedaluwarsa/rusak di `acp/session.go` dengan petunjuk langsung `/agy new`.

## [0.0.4] - 2026-12-08
- Audit ronde 3 (8 celah edge-case ditutup + regression test):
  1. Abaikan implicit forum-topic root stub (`ReplyToMessage.MessageID == MessageThreadID`) agar pesan biasa di topic forum tidak salah terbaca sebagai reply.
  2. Perbaiki nested `<b><b>` pada heading ber-bold (`### **Judul**`) dan auto-close/reopen blok kode ```` ``` ```` saat `SplitText` memotong respons panjang.
  3. Tambah retry `429 Too Many Requests` pada `SendDocument` multipart upload.
  4. Patuhi JSON-RPC 2.0 di `acp/parser.go` (pesan dengan `id` + `method` adalah server request, bukan `EventRPCResponse`).
  5. Gunakan context cleanup terpisah 3s saat `SIGTERM` agar `bubble.Finalize` tetap terkirim meski parent `ctx` sudah cancelled.
  6. Sinkronkan `router/models.go` dengan output asli `agy models` (`gemini-4-hydrogen-{low,medium,high,xhigh}` + raw ID valid) dan dukung custom chat allowlist di `router/classify.go`.

## [0.0.3] - 2026-12-08
- Audit ronde 2 (3 celah nyata ditutup + regression test):
  1. Hormati field `deliver` di `internal/cron/runner.go` (`"local"` tidak boleh kirim stdout ke Telegram; hanya `"telegram"` yang mengirim) + kunci timezone `Asia/Jakarta` agar `da-morning.sh`/`da-evening.sh`/`da-task-reminders.sh` tidak spam log ke DM Topic 13872.
  2. Port handler tombol inline Daily Assistant (`da:start|done|snooze|reschedule|pause|locked`) ke `internal/cron/callback.go` + dukungan `callback_query` di `internal/telegram/{types,client,poller}.go`.
  3. Drain sisa `turnHandle.Progress` setelah `turnHandle.Done` di `internal/router/dispatcher.go` sebelum `bubble.Finalize` agar baris `tool_call` terakhir tidak pernah hilang karena randomisasi `select` Go.

## [0.0.2] - 2026-12-08
- Hardening pasca-audit (7 celah ditutup + regression test):
  1. Pisahkan `TurnHandle{Progress, Done}` di `internal/acp/session.go` dan hentikan pengisian channel oleh `agent_message_chunk` delta agar `TurnDone`/`TurnError`/`TurnSteered` tidak pernah ter-drop pada respons panjang (>128 chunk).
  2. Perbaiki urutan `MarkdownToHTML` di `internal/telegram/format.go` (`reLink` sebelum `reInlineCode`) agar tautan ber-backtick seperti `` [`file.go`](file:///...) `` tidak menghasilkan nested `<code><code>...</code></code>` yang ditolak Telegram HTTP 400; turunkan batas split chunk ke `3500`.
  3. Serialisasi HTTP send/edit di `internal/telegram/progress.go` dengan `sendMu` agar `AddLine` paralel sub-milidetik tidak memunculkan 2 bubble awal duplikat.
  4. Tambah `StopByUser()` & `TurnStopped` agar `/agy stop` di tengah turn tidak memicu pesan error susulan `"Koneksi AGY terputus."`.
  5. Tambah `Environment="PATH=..."` lengkap di `systemd/agy-tg.service` dan eksplisit `HOME`/`HERMES_HOME` di `internal/cron/runner.go`.
  6. Perbaiki pelaporan error saat unduhan lampiran inbound gagal pada pesan media tanpa caption.

## [0.0.1] - 2026-12-08
- Implementasi awal `agy-tg` modular Go native (pengganti terpadu `hermes-gateway` + `plugins/agy-router` + `agy-telegram-router` Rust + `load_hermes_ujang.py` tanpa dependency Python/Rust/CGO).
- Parity 100% seluruh slash command `/agy` (`on`, `off`, `status`, `new`, `stop`, `sessions`, `resume`, `model`, `usage`, `help`), alias model (`hydrogen`/`hidrogen`/`neon`/`default`), forum General normalization (`0 -> "1"`), persistent `agy acp --stdio` dengan mid-turn steering, single-bubble tool progress 500ms + `(×N)` + typing 4.5s, dan redaksi token/secret.
- Schema SQLite 100% kompatibel langsung dengan `sessions.sqlite` lama (`sessions`, `active`, `processed`, `jobs`, `topics`) + tabel `kv` untuk `update_offset`.
- Tambah dukungan inbound/outbound `MEDIA:` (limit upload naik ke 50 MiB), fallback ringan 9Router untuk `/agy off`, scheduler script cron (`jobs.json`), dan subcommand `hook-session-start` untuk AGY `SessionStart`.
