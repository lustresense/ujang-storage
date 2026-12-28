# Audit Arsitektur Menyeluruh `agy-tg` v0.0.7 (Neon Audit -> Handoff Hydrogen)

- **Tanggal Audit:** 2026-12-08
- **Target:** `/home/agentops/.hermes/agy-tg` (`v0.0.7`, 21 file Go produksi, 8 file unit test + 1 smoke test, `systemd/agy-tg.service`, integrasi `hooks.json`, `sessions.sqlite`, `~/.hermes/cron/jobs.json`, dan script Daily Assistant)
- **Baseline Terverifikasi:**
  - `go test -race -count=1 ./...`: **PASS** di seluruh 8 package (`internal/{acp,config,cron,fallback,hook,router,state,telegram}`).
  - Service live `agy-tg.service`: `active (running)` sejak `14:19:27 WIB` (PID `1602948`, RSS daemon ~16 MB).
  - Status perubahan kode saat audit: **0 file kode diubah** (murni audit & spesifikasi perbaikan untuk dieksekusi Hydrogen).

---

## Ringkasan Eksekutif

Arsitektur dasar `agy-tg` v0.0.7 sudah solid untuk fondasi single-binary Go (`12 MB`, ~16 MB RSS daemon) dan mampu melayani Telegram -> `agy acp --stdio` dengan `Alt+M` mid-turn steering serta `session/resume`.

Namun audit baris-demi-baris di seluruh codebase + pengujian live terhadap integrasi `~/.hermes/cron/jobs.json` dan script Daily Assistant menemukan **18 celah & gap nyata** yang belum tertangkap di 6 ronde audit sebelumnya:
- **4 P0 (Critical):** race condition mematikan sesi yang sedang diakuisisi, race command kontrol vs `SpawnAndOpen`, bug reply + `/agy <cmd>` berubah jadi prompt/steer LLM, serta rusaknya eskalasi cron Daily Assistant (`once` + ketergantungan CLI `hermes` & `state.db`).
- **7 P1 (High):** ordering race batch & album foto self-steering, kebocoran delta Turn 1 ke Turn 2 saat steering, potensi deadlock 30 menit pada server JSON-RPC request & line >4 MiB, bug `ErrTail()` mengambil *head* (bukan *tail*) tanpa redaksi, hilangnya balasan final saat blip jaringan/5xx, bug `MEDIA:~/...` & ekstensi Office/audio, serta blindspot logging operasional.
- **6 P2 (Medium):** race overflow `ProgressBubble` + `p.shown` optimistik + blocking HTTP di select loop, bug byte-vs-rune di `SplitText` & ekspansi HTML >4096 char, race history 9Router fallback, bug duplikat env `os.Environ()` di cron/callback + buffer tanpa batas, celah redaksi JWT/Notion/quoted Bearer, serta validasi model & UX slash command.
- **1 P3 (Low / Operational Hygiene):** shutdown ordering, hardening systemd, path hardcoded di hook, dial timeout berantai, dan peta parity plugin Hermes lama sebelum cleanup 4.32 GB.

---

## Daftar Temuan Detail

### P0 - Critical (Wajib Beres Lebih Dulu)

#### [P0-1] Race Condition `ReapIdleSessions` vs `handlePrompt` (Mematikan Sesi yang Baru Diakuisisi)
- **Lokasi:** [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L74-L95), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L354-L393)
- **Akar Masalah:** `handlePrompt` mengunci `topicGate(key)`, memanggil `acquireSessionLocked` (baris 365) yang mengembalikan sesi idle yang masih hidup, lalu menulis ke SQLite (`Record` & `StartJob`, baris 371-378) sebelum memanggil `StartOrSteerPrompt` (baris 381) dan mengisi `d.running[key]` (baris 391). Sementara itu, `ReapIdleSessions` hanya mengunci `d.mu` **tanpa** menghormati `topicGate(key)` maupun tanda "sedang diakuisisi".
- **Dampak:** Jika reaper berjalan tepat di jendela antara baris 365 dan 381 (saat sesi sudah lewat `maxIdle`), reaper menghapus `d.streams[key]` dan memanggil `s.Kill()`. Baris 381 langsung gagal dengan `"Stream AGY sudah berakhir."` pada chat user yang sah.
- **Perbaikan:**
  1. Tambahkan state per-topic `spawning/acquiring` (atau cek `gate.TryLock()` di `ReapIdleSessions` sehingga topic yang sedang memegang `topicGate` dilewati oleh reaper).
  2. Sentuh `sess.TouchActivity()` di dalam `acquireSessionLocked` saat mengembalikan sesi warm yang sudah ada.
- **Regression Test:** Test konkuren `handlePrompt` (dengan delay buatan sebelum `StartOrSteerPrompt`) + `ReapIdleSessions(1ms)` memastikan sesi aktif tidak pernah dibunuh di tengah akuisisi.

#### [P0-2] Race Condition Command Kontrol (`/agy stop`, `new`, `resume`, `model`) vs Window `SpawnAndOpen` + Tidak Ada Context Cancel
- **Lokasi:** [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L248-L334), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L619-L641), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L98-L145)
- **Akar Masalah:**
  1. `ActionNew`, `ActionResume`, `ActionModel`, dan `ActionStop` mengecek `d.isTopicBusy(key)` / `d.removeRunningAndSession(key)` **tanpa** memegang `topicGate(key)` dan tanpa melacak fase `SpawnAndOpen`.
  2. Saat `handlePrompt` sedang berada di dalam `SpawnAndOpen` (bisa 2-55 detik: 20s `initialize` + 20s `session/resume` + 15s `session/set_model`), `d.running[key]` dan `d.streams[key]` masih kosong.
  3. `acp.SpawnAndOpen` tidak menerima `context.Context`, sehingga tidak bisa dibatalkan oleh `/agy stop` maupun `SIGTERM`.
- **Dampak:**
  - `/agy stop` saat cold-start membalas `"Tidak ada proses AGY aktif."`, lalu beberapa detik kemudian prompt tetap jalan.
  - `/agy new`, `/agy resume`, atau `/agy model` saat cold-start lolos guard busy, menulis ke SQLite, lalu langsung ditimpa oleh `SpawnAndOpen` yang baru selesai.
  - Saat `SIGTERM`, goroutine yang macet di `SpawnAndOpen` melampaui timeout shutdown 10 detik di `poller.go` dan berpotensi meninggalkan proses anak `agy` yatim.
- **Perbaikan:**
  1. Ubah signature menjadi `SpawnAndOpen(ctx context.Context, agyBin, homeDir, model, conversationID string)` dan gunakan `ctx` pada `exec.CommandContext` + `select` di `rpc()` (tetap pastikan `s.Kill()` membunuh seluruh `-PID` process group saat `ctx.Done()`).
  2. Simpan `cancelSpawn context.CancelFunc` (dan/atau `inFlightSpawn bool`) per `topicKey` di bawah `d.mu`:
     - `isTopicBusy(key)` mengembalikan `true` jika `inFlightSpawn[key]` ada.
     - `/agy stop` memanggil `cancelSpawn()` jika sedang spawning.
     - `/agy new`, `/agy resume`, `/agy model` memegang `topicGate(key)` saat mengecek busy + drop session + update SQLite.
- **Regression Test:** Test fake `agy` yang delay 2 detik saat `initialize`: verifikasi `/agy new`/`/agy model` ditolak sebagai busy, `/agy stop` langsung membatalkan spawn dalam <200ms, dan `ctx` cancel membunuh proses anak seketika.

#### [P0-3] Bug Reply-to + `/agy <subcommand>` Dieksekusi Sebagai Prompt LLM (Bisa Salah Steer Saat `/agy stop`!)
- **Lokasi:** [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L172-L184), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L566-L617)
- **Akar Masalah:** Untuk pesan `explicit == true` (`/agy ...`), `HandleMessage` memanggil `buildPromptText` lebih dulu, baru `ParseCommand(promptText)`. Masalahnya, `buildPromptText` menempelkan `[Replying to: ...]\n\n` di depan teks hasil `StripAgyCommand`.
- **Dampak:** Jika Owner me-reply pesan lama lalu mengetik `/agy stop`, `/agy status`, `/agy new`, `/agy usage`, atau `/agy model neon`, `promptText` menjadi `"[Replying to: ...]\n\nstop"`. `ParseCommand` gagal mengenali subcommand dan mengirimkannya sebagai `ActionPrompt` ke AGY. Jika AGY sedang sibuk, `/agy stop` malah **menyetir (`Alt+M`)** turn aktif dengan teks `"stop"` alih-alih menghentikannya!
- **Perbaikan:**
  1. Parse command langsung dari `raw` teks/caption milik pesan utama (setelah `StripBotMention` + `StripAgyCommand`) **sebelum** mengunduh media atau menempelkan `[Replying to: ...]`.
  2. Jika hasil `ParseCommand` adalah command kontrol (bukan `ActionPrompt`), jalankan command kontrol tersebut tanpa perlu download media/reply context.
  3. Hanya jika hasilnya `ActionPrompt`, baru gabungkan `[Replying to: ...]`, lampiran reply, teks prompt, dan lampiran pesan utama.
- **Regression Test:** Unit test mengirim `/agy stop`, `/agy status`, `/agy model neon` sambil me-reply pesan lain -> wajib dieksekusi sebagai `ActionStop`/`ActionStatus`/`ActionModel`, bukan `ActionPrompt`.

#### [P0-4] Parity Cron Daily Assistant Patah: Job `once` Dinamis Tidak Jalan + Ketergantungan `hermes` CLI & `state.db`
- **Lokasi:** [runner.go](file:///home/agentops/.hermes/agy-tg/internal/cron/runner.go#L66-L183), [da_run.py](file:///home/agentops/.hermes/skills/productivity/daily-assistant/scripts/da_run.py#L633-L651), [da-evening-escalation.py](file:///home/agentops/.hermes/scripts/da-evening-escalation.py#L40-L63), [jobs.json](file:///home/agentops/.hermes/cron/jobs.json)
- **Bukti Live Terverifikasi:**
  1. `da-evening.sh` (`da_run.py:636-650`) tiap pukul 19:30 WIB menjadwalkan 3 job eskalasi dinamis (`19:45`, `20:15`, `21:00`) dengan `schedule.kind == "once"` dan `schedule.run_at` (ISO-8601 `+07:00`) melalui `subprocess.run(["hermes", "cron", "create", ...])`.
  2. `agy-tg` `cron.Runner` hanya membaca `jobs.json` **sekali saat startup** (tidak ada file watcher / periodic reload) dan `cronSpec()` (baris 170-183) **mengabaikan `kind == "once"`** (`default: return "", false`). Akibatnya ketiga eskalasi sore Daily Assistant **tidak akan pernah dieksekusi**.
  3. `runner.go:162` hanya mengirim stdout ke Telegram jika `deliver == "telegram"`, padahal banyak job di `jobs.json` memakai `deliver == "origin"`.
  4. `runner.go:104` membuang error return dari `r.RunOne(ctx, j)` sehingga script hilang atau gagal kirim Telegram tidak tercatat di log sama sekali.
  5. `runner.go` tidak memakai overlap guard (`robcron.SkipIfStillRunning`) sehingga job interval 1 menit (`dalang_tick`) bisa menumpuk paralel jika eksekusi >1 menit.
  6. `runner.go` tidak memperbarui `last_run_at`, `last_status`, `repeat.completed`, maupun `~/.hermes/cron/ticker_heartbeat`.
  7. **Blocker Cleanup Stack Lama:**
     - `/home/agentops/.local/bin/hermes` menjalankan `/home/agentops/.hermes/hermes-agent/venv/bin/python` -> menghapus `~/.hermes/hermes-agent/` akan merusak `da_run.py`!
     - `da-evening-escalation.py:44-52` membaca `~/.hermes/state.db` (`messages WHERE role = 'user'`) untuk mengecek apakah Owner sudah membalas check-in. Karena `hermes-gateway` sudah mati, `state.db` tidak lagi menerima pesan baru -> eskalasi sore akan selalu menganggap Owner tidak membalas!
- **Perbaikan:**
  1. Di `internal/cron/runner.go`:
     - Tambah reload periodik `jobs.json` (cek `mtime`/`size` tiap 15-30 detik, atau reconcile scheduler) + dukungan penuh `schedule.kind == "once"` (`run_at` RFC3339, eksekusi sekali lalu tandai `enabled: false, state: "completed"` secara atomic di `jobs.json`).
     - Dukung `deliver == "telegram"` **dan** `deliver == "origin"` (selama `origin.platform == "telegram"`).
     - Pasang per-job overlap guard (`sync.Map` / mutex per job ID) dan log setiap start/ok/error/delivery-error.
     - Tambah subcommand CLI ringan `agy-tg cron create ...` (atau helper JSON atomic) agar `da_run.py` bisa lepas total dari binary `hermes`.
     - Perbarui `ticker_heartbeat` (dan opsional `last_run_at`/`last_status` atomic) bila diperlukan monitoring.
  2. Di sisi integrasi Daily Assistant (sebelum hapus stack lama):
     - Catat timestamp pesan user terakhir per topic/chat di tabel `kv` atau `topics` di `sessions.sqlite` (atau perbarui `da-evening-escalation.py` agar mengecek `sessions.sqlite` / AGY brain transcript, bukan hanya `state.db`).
- **Regression Test:** Test `once` job dinamis yang ditambahkan ke `jobs.json` setelah `Runner.Start()` harus terdeteksi, jalan tepat 1 kali, menandai selesai, tidak jalan ulang; test overlap guard & `deliver == "origin"`.

---

### P1 - High (Stabilisasi Produksi & Keandalan Harian)

#### [P1-1] Ordering Race dalam Batch `getUpdates` & Album Foto (`media_group_id`) Saling Steer
- **Lokasi:** [poller.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/poller.go#L88-L112), [types.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/types.go#L21-L40)
- **Akar Masalah:**
  1. `poller.go` langsung `go p.handler(ctx, msg)` untuk setiap update dalam satu batch `getUpdates`. Urutan goroutine tidak deterministik: jika batch berisi `["/agy on", "tolong cek ini"]` atau 2 pesan berurutan, pesan ke-2 bisa dieksekusi sebelum pesan ke-1 (bocor ke 9Router fallback atau steer terbalik).
  2. `poller.go:92` menyimpan `offset` ke SQLite **sebelum** handler selesai/claim.
  3. `types.go` belum memiliki field `MediaGroupID string` (`json:"media_group_id,omitempty"`). Saat Owner mengirim album 3 screenshot sekaligus, Telegram mengirim 3 `Message` terpisah dalam <200ms -> `agy-tg` memicu 3 `handlePrompt` paralel di topic yang sama sehingga foto #2 langsung men-steer/membatalkan foto #1 (caption hilang), dan foto #3 men-steer foto #2!
- **Perbaikan:**
  1. Tambah `MediaGroupID string` di `telegram.Message` dan media-group coalescer per `(chat, thread, media_group_id)` dengan debounce singkat (~600-800ms) yang menggabungkan caption + seluruh file lampiran menjadi **1 prompt terpadu**.
  2. Untuk urutan non-blocking lintas topic tapi terurut di dalam topic yang sama: pertahankan dispatch berurutan untuk fase ingress/claim/command-kontrol per topic (channel antrean kecil per topic untuk fase ingress, sementara eksekusi turn tetap asinkron agar `Alt+M` steering tetap jalan real-time!).
- **Regression Test:** Test batch `["/agy on", "halo"]` selalu masuk AGY (tidak pernah bocor ke fallback); test album 3 foto dengan `media_group_id` sama menghasilkan 1 prompt dengan 3 baris `[Attachment cached at: ...]` dan caption utuh.

#### [P1-2] Kebocoran Delta & Progress Turn 1 ke Turn 2 Saat Mid-Turn Steering (`Alt+M`)
- **Lokasi:** [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L247-L267), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L433-L450)
- **Akar Masalah:** `StartOrSteerPrompt` langsung mengganti `s.active` ke Turn 2 (`rpcID=N+1`) dan menulis `session/prompt` baru ke stdin, sebelum respons/pembatalan Turn 1 (`rpcID=N`) selesai mengalir dari stdout pipe. Karena notifikasi `session/update` (`agent_message_chunk`, `tool_call`) tidak memiliki `rpcID`, sisa chunk teks Turn 1 yang sudah terlanjur keluar di stdout setelah swap `s.active` akan **menempel di awal `response` Turn 2**.
- **Dampak:** Respons Turn 2 bisa diawali potongan kalimat terputus dari Turn 1 (atau baris tool lama masuk bubble Turn 2).
- **Perbaikan:**
  - Ketika `len(s.supersededIDs) > 0` (ada Turn 1 yang baru di-steer dan RPC response-nya belum diterima), evaluasi perilaku `agy acp --stdio` asli: apakah `agy` selalu mengirim RPC response untuk `old.rpcID` sebelum mulai memancarkan `agent_message_chunk` Turn 2?
    - Jika ya (verifikasi lewat test real ACP): tunda/abaikan `EventDelta` & `EventProgress` (atau buffer sampai `old.rpcID` selesai/timeout singkat mis. 300-500ms) sampai `supersededIDs` kosong, sehingga 0 byte dari Turn 1 bocor ke Turn 2.
    - Jika `agy` langsung menggabung steer ke stream baru tanpa langsung mengakhiri `old.rpcID`, tambahkan boundary reset saat `old.rpcID` akhirnya tiba (reset buffer hanya jika masih ada `superseded` yang mendahului, atau dokumentasikan perilaku ACP yang terukur).
- **Regression Test:** Fake ACP yang mengirim `agent_message_chunk("LEFTOVER_T1")` tepat setelah `STEER` diterima dan sebelum `rpcID(T1)` selesai -> pastikan respons Turn 2 tidak mengandung `"LEFTOVER_T1"`.

#### [P1-3] Server-Initiated JSON-RPC Requests & Line >4 MiB Dapat Menyebabkan Deadlock 30 Menit
- **Lokasi:** [parser.go](file:///home/agentops/.hermes/agy-tg/internal/acp/parser.go#L106-L130), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L172-L185), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L465-L482)
- **Akar Masalah:**
  1. `ParseLine` mengabaikan pesan yang memiliki `id` + `method` (server request dari `agy`, mis. `session/request_permission`, `ask_question`, atau callback client capability) tanpa membalas apa pun. Jika `agy` menunggu jawaban JSON-RPC atas `id` tersebut, turn akan **hang selama 30 menit (`TurnTimeout`)**.
  2. `readStdout` memakai `br.ReadBytes('\n')` tanpa batas memori sebelum mengecek `len(raw) <= 4*1024*1024`, lalu diam-diam membuang baris >4 MiB. Jika yang dibuang adalah `EventRPCResponse`, turn juga hang 30 menit.
  3. `CancelBestEffort` mengirim `"id"` pada `session/cancel` (padahal di spesifikasi ACP `session/cancel` adalah notification tanpa `"id"`).
- **Perbaikan:**
  1. Kenali `EventServerRequest` di `ParseLine` (simpan `RPCID` mentah & `Method`), lalu di `Session.handleParsed` segera kirim balasan JSON-RPC error standar `{"jsonrpc":"2.0","id":<id>,"error":{"code":-32601,"message":"Client method not supported"}}` (dan log warning `method`-nya) agar `agy` tidak pernah deadlock.
  2. Batasi alokasi baca per baris (mis. `bufio.Reader` loop dengan cap 8-16 MiB atau streaming discard), dan jika baris melebihi batas, log warning serta tetap ekstrak/laporkan error bila perlu.
  3. Kirim `session/cancel` sesuai protokol ACP (notification tanpa `"id"` atau verifikasi terhadap binary `agy` asli).
- **Regression Test:** Fake ACP mengirim `{"jsonrpc":"2.0","id":99,"method":"session/request_permission","params":{}}` dan menunggu balasan sebelum menyelesaikan turn -> pastikan `Session` membalas `-32601` dan turn selesai normal tanpa timeout.

#### [P1-4] `Session.ErrTail()` Mengambil *Head* (160 Rune Pertama), Bukan *Tail*, dan Tidak Direduksi Secret-nya
- **Lokasi:** [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L504-L513), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go#L238)
- **Akar Masalah:**
  - `if len(runes) > 160 { return string(runes[:160]) }` mengambil **awal** stderr (biasanya warning lama / noise startup), bukan **akhir** stderr tempat pesan crash sebenarnya berada!
  - Baik `ErrTail()` maupun `parsed.RPCError` tidak melewati `RedactSensitive(...)` sebelum dikirim ke Telegram.
- **Perbaikan:**
  - Ganti ke `string(runes[len(runes)-160:])` dan lewatkan melalui `RedactSensitive(...)`.
  - Lewatkan juga `parsed.RPCError` di `session.go:238` melalui `RedactSensitive(...)`.
- **Regression Test:** Isi `errBuf` > 300 karakter dengan secret di ujung akhir -> pastikan `ErrTail()` mengembalikan 160 rune terakhir dengan secret ter-`[REDACTED]`.

#### [P1-5] Tidak Ada Retry Jaringan/5xx pada Pengiriman Final Telegram + Error Upload/Thread Silent
- **Lokasi:** [client.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/client.go#L120-L162), [client.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/client.go#L193-L234), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L556-L564)
- **Akar Masalah:**
  1. `postJSON` hanya retry pada HTTP `429`. Jika terjadi 1 kali TCP reset, TLS EOF, atau Telegram `502`/`503`/`504` saat mengirim jawaban akhir dari turn AGY yang berjalan 10 menit, `SendMessage` langsung gagal dan jawaban hilang permanen (sementara `jobs.status` sudah ditandai `completed`!).
  2. Di `deliverResponse` (`dispatcher.go:559-563`), jika `SendDocument` gagal (jaringan, >50 MiB, dll.), error hanya di-`log.Printf` dan Owner tidak diberi tahu bahwa file gagal dikirim.
  3. Di `sendOne` (`client.go:222`), jika Telegram menolak `400 Bad Request: message thread not found` (kasus nyata: cron `dalang_tick` di `jobs.json` punya `chat_id: "931592129"` (DM) dengan `thread_id: "20409"`!), retry hanya mematikan HTML tapi tetap mengirim `message_thread_id`, sehingga pengiriman selalu gagal.
  4. Di `SendMessage` (`client.go:193-199`), jika chunk ke-2 gagal, chunk ke-3 dst ikut dibatalkan tanpa retry.
- **Perbaikan:**
  1. Tambahkan retry dengan backoff singkat (mis. 500ms, 1.5s, maks 3 percobaan) pada `postJSON` khusus error jaringan transient & HTTP `5xx` (kecuali `getUpdates` yang sudah punya backoff sendiri di `poller.go` dan `sendChatAction` yang best-effort).
  2. Di `sendOne`, jika HTTP `400` mengandung `"message thread not found"` dan `threadID != ""`, retry 1 kali tanpa `message_thread_id` (dan log warning).
  3. Di `deliverResponse`, jika `SendDocument` gagal, kirim pesan peringatan singkat `"⚠️ Gagal mengirim lampiran <nama>: <alasan>"` (yang sudah di-scrub) ke chat.
- **Regression Test:** Mock server mengembalikan `502` sekali lalu `200` -> `SendMessage` sukses; mock server mengembalikan `400 message thread not found` saat ada `message_thread_id` -> retry tanpa thread ID sukses; gagal `SendDocument` mengirim notifikasi kegagalan ke user.

#### [P1-6] Celah `MEDIA:` Outbound: `MEDIA:~/...` Diabaikan, Ekstensi Dokumen/Audio Terbatas, dan Kegagalan Silent
- **Lokasi:** [media.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/media.go#L11-L18), [media.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/media.go#L129-L182)
- **Akar Masalah:**
  1. `mediaLineRe` (`^\s*MEDIA:(/[^\s]+)\s*$`) mewajibkan awalan `/`, sehingga format `MEDIA:~/.hermes/cache/...` (yang tertulis di `MEMORY.md`!) **tidak pernah dikenali** dan bocor sebagai teks mentah. Path berspasi juga tidak didukung.
  2. `allowedAttachExts` tidak memasukkan `.docx`, `.xlsx`, `.pptx`, `.webm`, `.mp3`, `.ogg`, `.wav`, `.html`, `.svg` (padahal Owner rutin bekerja dengan `.docx` & audio/video).
  3. Jika sebuah baris `MEDIA:...` ditolak (file tidak ada, >50 MiB, di luar `CacheDir`, atau ekstensi ditolak), tidak ada log maupun catatan jelas.
- **Perbaikan:**
  1. Terima `MEDIA:` dengan prefix `/` maupun `~/` (ekspansi `~` menggunakan `cfg.HomeDir`, tetap divalidasi ketat dengan `EvalSymlinks` + `filepath.Rel` di dalam `safeRoot`), serta dukung spasi di path dengan `TrimSpace` (setelah `MEDIA:`).
  2. Tambah ekstensi aman yang dibutuhkan workflow Owner: `.docx`, `.xlsx`, `.pptx`, `.webm`, `.mp3`, `.ogg`, `.wav`, `.html`, `.svg`.
  3. Log alasan penolakan `MEDIA:` (tanpa membocorkan path sensitif ke user).
  4. *(Opsional UX)* Kirim gambar `.png`/`.jpg`/`.jpeg`/`.webp` <=10 MiB lewat `sendPhoto` (atau pertahankan `sendDocument` jika Owner ingin kualitas lossless tanpa kompresi Telegram - catat sebagai opsi konfigurasi).
- **Regression Test:** Test `MEDIA:~/.hermes/cache/report.docx` dan path berspasi di dalam `CacheDir` terlampir aman; test symlink escape `~/../etc/passwd` tetap ditolak 100%.

#### [P1-7] Observability Blindspot (Zero Log Siklus Turn & Error di `journalctl`)
- **Lokasi:** [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go), [session.go](file:///home/agentops/.hermes/agy-tg/internal/acp/session.go), [runner.go](file:///home/agentops/.hermes/agy-tg/internal/cron/runner.go)
- **Bukti Live:** `journalctl --user -u agy-tg.service` setelah cutover hanya mencetak 4 baris startup (14:19:27) dan **0 baris log** saat memproses chat masuk maupun saat pesan `6573` (`"gimana?"`, 14:23:42) selesai tanpa balasan teks yang terlihat di transcript.
- **Dampak:** Saat terjadi kegagalan senyap (kuota habis, empty response, akun ganti, model ditolak, cron gagal), debugging di server menjadi buta.
- **Perbaikan:** Tambahkan log terstruktur ringkas (tanpa isi prompt/secret!) untuk:
  - Ingress authorized: `msg chat=... thread=... msg=... explicit=... action=...`
  - ACP lifecycle: `acp spawn/resume key=... sid=... model=... elapsed=... err=...`
  - Turn outcome: `turn done/steered/stopped/error/timeout key=... sid=... resp_bytes=... stop_reason=... elapsed=...`
  - Cron execution: `cron start/ok/fail/deliver job=... elapsed=... err=...`
  - Fallback 9Router: `fallback ok/fail key=... model=... elapsed=...`
- **Regression Test:** Pastikan fungsi logging/formatting tidak pernah mencetak `TelegramToken`, `FallbackAPIKey`, atau teks prompt mentah.

---

### P2 - Medium (Kualitas, Edge Case, & Hardening)

#### [P2-1] `ProgressBubble` Race Overflow + Optimistic `p.shown` + Synchronous HTTP di Loop `select`
- **Lokasi:** [progress.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/progress.go#L112-L131), [progress.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/progress.go#L224-L248), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L427-L435)
- **Akar Masalah:**
  1. Saat overflow `> charLimit` (`progress.go:112-130`), `p.mu` dilepas di baris 119 sebelum `p.sendMu` dikunci di baris 121. Timer `flushTimer` yang kebetulan sudah terbangun sebelum `stopTimerLocked` bisa masuk ke `flush(ctx, true)` lebih dulu dan mengedit `oldID` dengan `p.lines` baru (1 baris), merusak bubble lama.
  2. Di `flush()` (baris 225) dan `Finalize()` (baris 157), `p.shown = body` di-set **sebelum** `EditMessage` benar-benar sukses. Jika `EditMessage` gagal karena rate-limit/network blip, `Finalize()` mengira bubble sudah up-to-date dan tidak melakukan flush ulang!
  3. Di `dispatcher.go:433`, `bubble.AddLine(ctx, pmsg.Text)` dipanggil sinkron di dalam loop `select` `handlePrompt`. Jika HTTP `EditMessage`/`SendTyping` tertahan 5-30 detik, `handlePrompt` terlambat menangkap `turnHandle.Done` atau `ctx.Done()`.
- **Perbaikan:**
  1. Perbaiki `deliverSerialized` agar mengembalikan `ok bool`; hanya perbarui `p.shown = body` dan `p.lastEdit = time.Now()` jika HTTP send/edit sukses.
  2. Pada split overflow, ambil `sendMu` sebelum mereset `p.msgID`/`p.lines` (dengan urutan lock konsisten `sendMu -> mu` seperti di `flush` dan `Finalize` agar tidak pernah deadlock).
  3. Pisahkan pengiriman `SendTyping` dari `deliverSerialized` (sudah ada loop `StartTyping` 4.5s) atau beri timeout pendek (`5s`) pada edit progress agar tidak pernah menahan loop `handlePrompt` puluhan detik.
- **Regression Test:** Mock `EditMessage` gagal pada panggilan ke-1 lalu sukses pada `Finalize()` -> pastikan `Finalize()` tetap mengirim edit yang tertunda; test urutan lock di bawah `-race` saat overflow bersamaan dengan timer flush.

#### [P2-2] Bug Byte-vs-Rune di `SplitText` & Ekspansi HTML >4096 Karakter di `MarkdownToHTML`
- **Lokasi:** [format.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/format.go#L10-L80), [format.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/format.go#L110-L148)
- **Akar Masalah:**
  1. `SplitText` (`format.go:112-118`) membandingkan `idx` (offset **byte** dari `strings.LastIndex`) dengan `windowLimit/3` (jumlah **rune**). Pada teks multibyte (emoji, karakter Arab Khatmine, box-drawing), `idx` bisa lebih besar dari `windowLimit/3` meski baru sepersepuluh teks, menghasilkan pemotongan terlalu dini/tidak merata.
  2. Chunk `tail` terakhir (`format.go:138-143`) yang diprefix ulang ```` ```lang\n ```` bisa melampaui `limit` dan tidak dicek ulang apakah fence-nya sudah tertutup.
  3. `MarkdownToHTML` pada chunk 3500 rune yang penuh kode (`<`, `>`, `&` -> `&lt;`, `&gt;`, `&amp;`) atau banyak tautan HTML mudah mengembang >4096 karakter sehingga ditolak Telegram `400 message is too long` dan jatuh ke teks polos (seluruh formatting hilang).
  4. Belum mengonversi `*italic*`, `~~strikethrough~~`, `> blockquote`; `reLink` patah pada URL yang mengandung `)` (mis. Wikipedia); `reFencedCode` patah pada blok 4-backtick (```` ```` ````).
- **Perbaikan:**
  1. Bandingkan threshold dalam satuan rune: `runeIdx := len([]rune(window[:idx])); if runeIdx > windowLimit/3`.
  2. Di `SendMessage` (`client.go:191-200`), jika `htmlMode == true` dan `len([]rune(MarkdownToHTML(chunk))) > 4000`, pecah ulang chunk tersebut dengan limit lebih kecil (mis. 2000) sebelum kirim agar tidak terpaksa jatuh ke plain text.
  3. Tambah dukungan `*italic*`, `~~strikethrough~~`, `> blockquote`, dan handle 4-backtick fence / URL ber-kurung dasar.
- **Regression Test:** Test `SplitText` dengan string Arab/emoji 5000 rune; test `MarkdownToHTML` dengan 3500 rune karakter `<tag>&` tidak melebihi batas 4096 saat dikirim lewat `SendMessage`.

#### [P2-3] `fallback/ninerouter.go`: Race History (Lost Update), Tanpa Persistensi, & Media Mismatch
- **Lokasi:** [ninerouter.go](file:///home/agentops/.hermes/agy-tg/internal/fallback/ninerouter.go#L69-L146), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L528-L545)
- **Akar Masalah:**
  1. `Complete` membaca snapshot `prev`, melepas `c.mu` selama request HTTP (hingga 120s), lalu menimpa `c.history[topicKey] = append(prev, ...)`. Dua pesan cepat di mode `/agy off` akan saling menghapus riwayat satu sama lain.
  2. `handleFallback` (`dispatcher.go:532`) mengabaikan `mediaErr` dan mengirim string `[Attachment cached at: ...]` ke 9Router (model chat HTTP stateless tanpa tool baca file).
  3. `handleFallback` tidak memakai `flushCtx` berbatas waktu saat `SIGTERM` (berbeda dari `handlePrompt`).
- **Perbaikan:**
  1. Serialisasi per-topic di `handleFallback` memakai `topicGate(key)` (atau append ke `c.history[topicKey]` terkini di bawah lock, bukan `prev` lama).
  2. Jika pesan media masuk saat `/agy off`, balas error unduhan jika `mediaErr != nil`, dan beri catatan singkat bahwa mode `/agy off` (9Router) hanya teks (arahkan `/agy <pesan>` atau `/agy on` untuk analisis file/gambar).
- **Regression Test:** Test 2 panggilan `Complete` paralel pada topic sama tidak menghilangkan salah satu pasangan user/assistant dari `history`.

#### [P2-4] Bug Duplikat `HOME`/`HERMES_HOME` di `os.Environ()` + Unbounded Stdout/Stderr Cron + Callback Non-`da:`
- **Lokasi:** [runner.go](file:///home/agentops/.hermes/agy-tg/internal/cron/runner.go#L144-L153), [callback.go](file:///home/agentops/.hermes/agy-tg/internal/cron/callback.go#L54-L56), [callback.go](file:///home/agentops/.hermes/agy-tg/internal/cron/callback.go#L90-L95)
- **Akar Masalah:**
  1. `append(os.Environ(), "HOME=...", "HERMES_HOME=...")` menyisakan key duplikat jika `os.Environ()` sudah berisi `HOME`/`HERMES_HOME`. Pada glibc Linux, `getenv()` mengambil entri **pertama**, bukan yang di-append di belakang!
  2. `var stdout, stderr bytes.Buffer` di `runner.go:150` tidak dibatasi ukurannya (script rusak yang spam loop bisa menyebabkan OOM).
  3. `CallbackHandler.Handle` (`callback.go:54`) langsung `return` tanpa `AnswerCallbackQuery` untuk `cb.Data` yang tidak berawalan `"da:"`, membuat tombol di Telegram berputar (loading spinner) selama 30 detik.
- **Perbaikan:**
  1. Buat helper `setEnv(base []string, k, v string) []string` yang mengganti key eksisting (bukan append duplikat) dan pakai di `runner.go` & `callback.go`.
  2. Gunakan capped buffer (mis. maks `512 KiB`) untuk stdout/stderr script cron.
  3. Untuk callback non-`da:` dari Owner, panggil `AnswerCallbackQuery(ctx, cb.ID, "", false)` agar spinner langsung hilang.
- **Regression Test:** Unit test `setEnv` menimpa `HOME` lama (bukan duplikat) dan capped buffer memotong output >512 KiB tanpa panic/OOM.

#### [P2-5] Celah Redaksi Token/Secret di `internal/acp/redact.go`
- **Lokasi:** [redact.go](file:///home/agentops/.hermes/agy-tg/internal/acp/redact.go#L5-L86)
- **Akar Masalah:**
  1. Belum mendeteksi JWT (`eyJ...` seperti `--token eyJ...` milik `cloudflared`), Notion token (`ntn_`, `secret_`), GitHub fine-grained (`github_pat_`), AWS (`AKIA`), Google OAuth (`ya29.`), dan kredensial URL (`https://user:pass@host`).
  2. Deteksi `Bearer` (`lower == "bearer"`) gagal bila diapit tanda kutip seperti `'Bearer` atau `"Bearer` (mis. `curl -H 'Bearer secret123'`).
- **Perbaikan:**
  1. Strip tanda kutip pembuka/penutup sebelum cek `"bearer"` (tetap pertahankan tanda kutip atau ganti token berikutnya dengan `[REDACTED]`).
  2. Tambahkan deteksi prefix `eyJ` (panjang >=30 & memiliki 2 titik `.`), `ntn_`, `secret_`, `github_pat_`, `AKIA`, `ya29.`, serta pola `://[^/\s:@]+:[^/\s@]+@`.
- **Regression Test:** Test semua pola di atas (`'Bearer abc'`, JWT 3-segmen, `ntn_...`, `github_pat_...`, `https://u:p@host`) wajib ter-`[REDACTED]`.

#### [P2-6] Validasi Model, Account-Switch Recovery, Slash Command UX, & Cache Inbound
- **Lokasi:** [models.go](file:///home/agentops/.hermes/agy-tg/internal/router/models.go#L13-L23), [dispatcher.go](file:///home/agentops/.hermes/agy-tg/internal/router/dispatcher.go#L139-L151), [auth.go](file:///home/agentops/.hermes/agy-tg/internal/telegram/auth.go#L90-L96), [usage.go](file:///home/agentops/.hermes/agy-tg/internal/router/usage.go#L13-L37)
- **Akar Masalah:**
  1. `ValidModelName` menerima string non-spasi apa pun (termasuk typo `/agy model neoon` atau flag `-x`), menyimpannya ke SQLite, lalu baru meledak di prompt berikutnya. Selain itu, jika `session/set_model` gagal setelah ganti akun, topic tetap macet sampai Owner manual `/agy model default`.
  2. Slash command non-`/agy` (`/start`, `/new`, `/status`, `/model`, `/usage`, `/stop`) ditelan senyap tanpa balasan di mode sticky ON (rawan membingungkan Owner di mobile).
  3. `StripBotMention` bersifat case-sensitive (`@AgentSenseBot` tidak dibersihkan).
  4. `RunUsage` memakai `cmd.Output()` dan membuang `stderr` saat gagal, sehingga error kuota/auth tidak informatif.
  5. `~/.hermes/cache/inbound/` tidak pernah dibersihkan otomatis (tumbuh tanpa batas).
- **Perbaikan:**
  1. Perketat `ValidModelName` (`^[A-Za-z0-9][A-Za-z0-9._:-]{1,99}$`) atau validasi raw ID terhadap daftar `agy models` (dengan fallback regex ketat jika `agy models` timeout). Saat `session/set_model` gagal di `initSession`, tampilkan pesan error eksplisit + saran `/agy model default`.
  2. Di mode sticky ON, tangani `/start` (tampilkan `HelpText`) dan untuk command umum yang salah ketik tanpa prefix `/agy` (mis. `/new`, `/stop`, `/status`, `/usage`, `/model`, `/sessions`), balas petunjuk singkat: `"Pakai prefix /agy (mis. /agy status, /agy new)."` (jangan diam seribu bahasa).
  3. Buat `StripBotMention` case-insensitive.
  4. Tangkap `stderr` terbatas di `RunUsage` (lalu redaksi) agar error auth/CLI jelas.
  5. Tambahkan pembersihan otomatis file `~/.hermes/cache/inbound/` yang berusia >7 hari di goroutine reaper periodik (tanpa menyentuh subfolder cache lain!).
- **Regression Test:** Test case-insensitive `@AgentSenseBot`, test penolakan model `-invalid`, test hint `/status` di sticky ON, test cleanup hanya menghapus file `inbound/` >7 hari.

---

### P3 - Low / Operational Hardening & Parity Inventory

#### [P3-1] Hardening Shutdown, Systemd, Hook, Transport Dialer, & Peta Plugin Lama
1. **Shutdown Ordering (`cmd/agy-tg/main.go:89-120`):** Panggil `disp.Shutdown()` secara eksplisit sebelum `store.Close()` (dan batalkan spawn sebelum menunggu `poller` drain) agar goroutine lambat tidak menyentuh DB yang sudah ditutup.
2. **Systemd Unit (`systemd/agy-tg.service`):** Tambahkan `Environment="GOMEMLIMIT=128MiB"` dan `TimeoutStopSec=15s`.
3. **Hook `SessionStart` (`internal/hook/session_start.go:16`):** Ganti path hardcoded `/home/agentops/.hermes/skills/` di `bootstrapHeader` menggunakan `filepath.Join(hermesDir, "skills") + "/"` (tetap pertahankan parity output di `/home/agentops/.hermes`).
4. **Transport Dialer (`internal/telegram/client.go:55-72`):** Beri per-attempt dial timeout lebih pendek (mis. `4s` per percobaan, bukan `10s` x 4 = `40s`) agar fallback ke seed IPv4 cepat dan tidak menghabiskan 45s poll timeout.
5. **Test Coverage Gap:** `cmd/agy-tg` saat ini `[no test files]`; tambahkan smoke test CLI untuk `version`, `check`, dan `hook-session-start`.
6. **Peta Parity Plugin Hermes Lama (Untuk Keputusan Owner Sebelum Hapus Stack 4.32 GB):**
   - `plugins/agy-router` -> **Sudah 100% digantikan `agy-tg`**.
   - `plugins/dalang` -> `dalang_tick.py` (cron aktif 1 menit) masih meng-`import dlcore` dari `~/.hermes/plugins/dalang/`! **Jangan hapus `~/.hermes/plugins/dalang/`** selama `dalang_tick` masih enabled.
   - `plugins/research-controller-router` (`/riset`, `/research`) -> Tidak lagi dipanggil sejak `hermes-gateway.service` mati (konfirmasi Owner apakah masih dipakai).
   - `plugins/telegram_kanban` & `agy-kanban-worker.service` -> Terpantau `agy-kanban-worker.service` saat ini dalam kondisi `activating (auto-restart)` crash-loop (temuan terpisah di luar `agy-tg`, layak dicek bila masih dipakai).

---

## Checklist Blocker Sebelum Menghapus Folder Stack Lama (~4.32 GB)

Folder `~/.hermes/hermes-agent/` dan `~/.hermes/agy-telegram-router/` **BELUM BOLEH DIHAPUS** sebelum 4 hal ini tuntas:
1. `[P0-4]` `da_run.py` tidak lagi memanggil `hermes cron create` (ganti ke `agy-tg cron create` atau writer JSON atomic), dan `agy-tg` sudah mendukung live reload + `schedule.kind == "once"`.
2. `[P0-4]` `da-evening-escalation.py` tidak lagi bergantung eksklusif pada `~/.hermes/state.db` untuk mendeteksi balasan Owner.
3. `AGY_TG_DB_PATH` (`sessions.sqlite`) dipindahkan dari `~/.hermes/agy-telegram-router/runtime/sessions.sqlite` ke lokasi milik `agy-tg` sendiri (mis. `~/.hermes/agy-tg/runtime/sessions.sqlite`) sebelum folder `agy-telegram-router/` dihapus! *(Cek kritis: saat ini `agy-tg.service` masih memakai DB di dalam folder `agy-telegram-router/runtime/`!)*
4. `~/.hermes/plugins/dalang/` dipastikan tidak ikut terhapus selama cron `dalang_tick.py` masih aktif.

---

## Rencana Eksekusi Bertahap untuk Hydrogen

Agar perubahan rapi, aman dari regresi, dan tidak memutus obrolan live saat rollout:

1. **Fase 1 - Core Concurrency & ACP Safety (`P0-1`, `P0-2`, `P0-3`, `P1-2`, `P1-3`, `P1-4`):**
   - `SpawnAndOpen(ctx, ...)` + tracking `inFlightSpawn` & cancel via `/agy stop`.
   - Lindungi `ReapIdleSessions`, `ActionNew`, `ActionResume`, `ActionModel` dengan koordinasi `topicGate` + `TouchActivity`.
   - Parse `/agy <cmd>` sebelum `buildPromptText` menempelkan `[Replying to: ...]`.
   - Handle `EventServerRequest` (`-32601`), cap readStdout, perbaiki `ErrTail()` (tail + redact), redact `RPCError`, dan isolasi delta sisa saat steering.
2. **Fase 2 - Telegram Reliability, Media, & Formatting (`P1-1`, `P1-5`, `P1-6`, `P1-7`, `P2-1`, `P2-2`):**
   - Media-group coalescer (`media_group_id`) + ingress ordering per topic.
   - Retry transient network/5xx di `postJSON` + fallback `400 message thread not found` + notifikasi gagal `SendDocument`.
   - `MEDIA:~/...`, spasi path, ekstensi `.docx`/`.xlsx`/`.pptx`/audio/video.
   - Perbaikan `ProgressBubble` (`sendMu -> mu`, update `shown` hanya saat sukses), `SplitText` rune-index + HTML expansion guard, dan structured operational logging.
3. **Fase 3 - Cron Daily Assistant Parity, Fallback, & Security (`P0-4`, `P2-3`, `P2-4`, `P2-5`, `P2-6`, `P3-1`):**
   - Cron live reload `jobs.json`, dukungan `once`, `deliver == "origin"`, overlap guard, log error, `setEnv` non-duplikat, capped stdout/stderr, dan subcommand `agy-tg cron create`.
   - Perbaikan race `fallback/ninerouter.go`, redaksi JWT/Notion/quoted Bearer di `redact.go`, validasi model, UX slash command, cleanup `cache/inbound/` >7 hari, dan hardening systemd/shutdown.
4. **Fase 4 - Verifikasi & Dokumentasi:**
   - `go vet ./...`, `go test -race -count=1 ./...`, dan `go test -race -v -count=1 -tags=smoke ./tests/...`.
   - Build static binary `CGO_ENABLED=0`, restart `agy-tg.service` aman via transient timer, verifikasi live log di `journalctl`, lalu update `CHANGELOG.md` (`0.0.8`), `NOW/agy-tg.md`, dan `INDEX.md`.
