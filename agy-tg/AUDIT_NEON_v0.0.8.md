# Audit Mendalam `agy-tg` `v0.0.8` (Neon Forensic Audit - Full Codebase)

- **Tanggal:** `2026-12-08`
- **Cakupan Audit (100% Full Read + Runtime Check):**
  - Seluruh 22 file produksi Go di `/home/agentops/.hermes/agy-tg/` (`cmd/agy-tg`, `internal/{acp,config,cron,fallback,hook,router,state,telegram}`).
  - Integrasi eksternal: `da_run.py`, `da-task-action.py`, `da-evening-escalation.py`, 5 script cron aktif (`da-morning.sh`, `da-evening.sh`, `da-task-reminders.sh`, `dalang_tick.py`, `autopush-sketchbook.sh`), `~/.hermes/cron/jobs.json`, `~/.gemini/config/plugins/ujang-persona/`, unit systemd user, dan inspeksi read-only live DB `sessions.sqlite`.
  - Test & coverage baseline: `go test -race -cover ./...` (9/9 PASS; `cmd/agy-tg` `0.0%`, `router` `68.9%`, `acp` `73.6%`, `cron` `75.4%`, `telegram` `78.5%`, `state` `78.9%`, `fallback` `79.0%`, `hook` `86.5%`, `config` `90.0%`).
- **Tujuan Dokumen:** Blueprint patch `v0.0.9` untuk dieksekusi Hydrogen sebelum migrasi `sessions.sqlite` dan penghapusan stack legacy (`~4.32 GB`).
- **Verdict:** Ditemukan **20 temuan terverifikasi** (**4 P0/Critical**, **8 P1/High**, **5 P2/Medium**, **3 P3/Low**). Seluruh 4 P0 dan 8 P1 wajib ditambal di `v0.0.9` sebelum cutover DB dan cleanup stack lama.

---

## Ringkasan Temuan

| ID | Severity | Area | Lokasi | Ringkasan Celah |
|---|---|---|---|---|
| **C1** | **P0 (Critical)** | Message Loss | `internal/router/dispatcher.go:248-265` | Pesan dimulai path Linux (`/home/...`, `/etc/...`) atau slash command asing di-drop 100% diam-diam tanpa balasan/log |
| **C2** | **P0 (Critical)** | Concurrency / State Corruption | `internal/router/dispatcher.go:644-689` | `waitTurn` hapus `d.running[key]` sebelum `bubble.Finalize` & `store.Record`: `/agy new` atau `/agy resume` bisa ditimpa balik oleh sesi lama |
| **C3** | **P0 (Critical)** | Shutdown Panic / Race | `internal/telegram/poller.go:162-173, 225-233, 298, 326-332` | Goroutine/timer media-group bisa memanggil `p.wg.Add(1)` saat `p.wg.Wait()` berjalan di shutdown (Go runtime panic) |
| **C4** | **P0 (Critical)** | Stop Race | `internal/router/dispatcher.go:847-866` | Gap unlock antara hapus `d.spawning[key]` dan set `d.streams[key]`: `/agy stop` balas "Tidak ada proses aktif" padahal sesi baru lanjut jalan |
| **H1** | **P1 (High)** | Data Race | `internal/acp/session.go:217, 254, 490` | Read/write `s.SessionID` tanpa `s.mu` antara `initSession` dan `readStdout`/`replyUnsupported` |
| **H2** | **P1 (High)** | Functional Bug (Terbukti Live) | `internal/router/dispatcher.go:236-238`, `da-evening-escalation.py:61-65` | Key global `last_user_msg_ts` di live DB ditulis dari grup Sketchbook; bakal false-resolve eskalasi Daily Assistant (`-1004421355449:5`) |
| **H3** | **P1 (High)** | Functional Bug | `internal/cron/callback.go:151-156`, `internal/telegram/client.go:364-366` | Aksi `✅ Selesai` (`inline_keyboard: null`) mengirim `replyMarkup=nil` sehingga tombol lama tidak pernah hilang di Telegram |
| **H4** | **P1 (High)** | ACP Steering Bug | `internal/acp/session.go:296-343` | `s.supersededIDs` tidak pernah di-clear saat turn aktif selesai; 1 response superseded yang hilang mematikan live progress bubble selamanya |
| **H5** | **P1 (High)** | UX / Media Loss | `internal/router/dispatcher.go:279-295` | Kirim foto/dokumen dengan caption `/agy` saja (atau reply + `/agy`) dibalas `HelpText` dan media/reply dibuang |
| **H6** | **P1 (High)** | Cron Reliability | `internal/cron/runner.go:308-361`, `da_run.py:647-656` | `markOnceCompleted` menimpa `lastMod`/`lastSize` (missed reload job baru) + leak `jobSignatures`; `da_run.py` pakai `check=False` |
| **H7** | **P1 (High)** | Cron Orphan & `--repeat` Broken | `internal/cron/runner.go:57-76, 408-433`, `callback.go:94-107` | Subprocess cron/callback tidak pakai `Setpgid: true` (child orphan/hang saat timeout); flag `--repeat N` dari `create.go` diabaikan total oleh `runner.go` |
| **H8** | **P1 (High)** | File Race & Unbounded/Unredacted | `internal/telegram/client.go:438-491`, `internal/cron/callback.go:104-106, 131-141` | `sendDocumentOnce` close-while-read race pada `*os.File`; `callback.go` buffer unbounded + stderr tanpa redact + byte slice UTF-8 `[:80]` |
| **M1** | **P2 (Medium)** | Graceful Restart UX & DB State | `internal/router/dispatcher.go:592-594, 691-704`, `cmd/agy-tg/main.go:131-150` | `SIGTERM` menandai job aktif `"failed"` (bukan `"interrupted"`) + spam pesan ke Telegram; `main.go` tidak menunggu `cron.Runner` selesai stop |
| **M2** | **P2 (Medium)** | Security / Redaction Gap | `internal/acp/redact.go:76-118`, `internal/cron/runner.go:437`, `acp/session.go:452-457` | URL bot token Telegram (`/bot<id>:<token>`) lolos 100% dari `RedactSensitive`; cron stderr dicetak mentah; error `initialize` belum di-redact |
| **M3** | **P2 (Medium)** | ACP & Cron Hardening | `internal/acp/session.go:175, 300, 360-365`, `internal/cron/runner.go:268-272, 386-393` | `drainStderr` unbounded `ReadString`; pre-barrier steer `toolCallId` belum di-retire; stale `once` job spam log; `touchHeartbeat` non-atomic |
| **M4** | **P2 (Medium)** | Formatting & Poller HOL Blocking | `internal/telegram/format.go:17, 140, 177-191`, `internal/telegram/poller.go:313-316` | `reItalic` merusak glob `*.go ... *.md`; `SplitText` hapus indentasi code block & +4 rune closing fence; channel queue penuh (64) memblokir seluruh poller |
| **M5** | **P2 (Medium)** | Config / Cutover Hazard | `internal/config/config.go:58`, `systemd/agy-tg.service` | Default `AGY_TG_RUNTIME_DIR` masih di folder legacy `agy-telegram-router/runtime` dan unit systemd belum mengekspor `AGY_TG_DB_PATH` |
| **L1** | **P3 (Low)** | Parsing & Fallback Media | `internal/router/commands.go:70-75`, `internal/router/dispatcher.go:710-713` | `/agy model\nneon` (non-space whitespace) jatuh ke prompt; reply teks ke pesan media lama di `/agy off` tetap download media untuk 9Router teks |
| **L2** | **P3 (Low)** | Consistency & Hygiene | `session_start.go:22`, `client.go:527`, `usage.go:24-26`, `progress.go:115-166` | Header hook hanya sebut `state.db`; `DownloadMedia` pakai `c.http` (60s); `RunUsage` buffer unbounded; `AddLine` unlock/relock window |
| **L3** | **P3 (Low)** | DB Growth & Test Coverage | `internal/state/sqlite.go:154-179`, `cmd/agy-tg/main_test.go` | Tabel `processed` & `jobs` tanpa retention pruning; coverage `cmd/agy-tg` `0.0%` |

---

## Detail Temuan P0 (Critical)

### C1. Silent Message Drop untuk Path Linux (`/home/...`) & Slash Command Asing
- **Lokasi:** `internal/router/dispatcher.go:248-265`
- **Bukti:**
  ```go
  if !msg.HasMedia() && strings.HasPrefix(rawText, "/") {
      slashSrc = rawText
  } else if strings.HasPrefix(rawCap, "/") {
      slashSrc = rawCap
  }
  if slashSrc != "" {
      cmd := telegram.FirstTokenCommand(slashSrc)
      switch cmd {
      case "/help", "/start": ...
      case "/new", "/stop", ...: ...
      }
      return nil
  }
  ```
- **Skenario Gagal Nyata:** Di mode sticky ON (maupun OFF), jika Owner mengirim `/home/agentops/.hermes/agy-tg/AUDIT_NEON_v0.0.8.md baca ini` atau `/etc/hosts cek`, `strings.HasPrefix(rawText, "/")` bernilai `true`. Token pertama tidak cocok case `switch`, lalu fungsi langsung `return nil` di L264! Pesan sudah diklaim di tabel `processed`, tidak ada balasan, tidak ada log.
- **Fix Spec:**
  1. Cek apakah token pertama benar-benar Telegram bot command valid (`^/[a-zA-Z0-9_]{1,32}(@[a-zA-Z0-9_]+)?$`, **tanpa** karakter `/` kedua, titik, atau dash path).
  2. Jika token pertama bukan slash-command Telegram murni (seperti `/home/...` atau `/var/log/...`), **jangan** masuk blok `slashSrc`; teruskan sebagai pesan biasa!
  3. Untuk slash-command Telegram murni yang tidak dikenal di `switch` (seperti `/plan`, `/compact`, `/goal`), saat sticky ON teruskan ke AGY sebagai prompt (atau balas hint jelas), jangan di-drop diam-diam.

### C2. Race `waitTurn` vs `/agy new` / `/agy resume` Menimpa Balik Sesi Aktif di SQLite
- **Lokasi:** `internal/router/dispatcher.go:644-689` vs `382-427`
- **Bukti:**
  1. Saat ACP menyelesaikan Turn 1, `session.go:308` menyetel `s.active = nil` lalu mengirim `TurnDone`.
  2. `waitTurn` memanggil `d.removeRunningIfMatch(key, sess.PID, seq)` di **L644**, lalu melakukan `bubble.Finalize(flushCtx)` di **L652** (HTTP `editMessageText` ke Telegram, durasi 100ms sampai 5 detik).
  3. Di jendela waktu L644..L675, `d.isTopicBusy(key)` mengembalikan `false`! Jika Owner mengetik `/agy new` atau `/agy resume 2`, perintah sukses mengubah tabel `active` di SQLite (`ClearCurrent` / `Resume`) dan membalas berhasil.
  4. Begitu `bubble.Finalize` selesai, `waitTurn` lama mengeksekusi **L675**: `d.store.Record(user, chat, thread, sess.SessionID)` dan **menimpa balik `active` di SQLite dengan session ID lama**!
- **Fix Spec:**
  1. Jangan hapus `d.running[key]` sebelum state SQLite selesai diperbarui: pindahkan `d.removeRunningIfMatch(key, sess.PID, seq)` ke `defer` (atau setelah `Record` & `FinishJob` selesai, sebelum `deliverResponse` jika ingin allow fast next prompt, atau tetap sesudah `Record`).
  2. Sebagai lapis kedua, cek `d.isSessionStillCurrent(key, sess)` di bawah `d.mu` sebelum memanggil `d.store.Record(...)` (session sudah dicatat di L529 saat open; `Record` ulang di L675 hanya boleh jalan jika sesi belum diganti oleh `/agy new` / `/agy resume`).

### C3. Shutdown Panic / Race `sync.WaitGroup.Add(1)` vs `wg.Wait()` di `Poller`
- **Lokasi:** `internal/telegram/poller.go:162-173, 184-190, 225-233, 298, 326-332`
- **Bukti:**
  - `Run()` memanggil `p.stopMediaGroups()` (L162) lalu langsung `p.wg.Wait()` (L166).
  - Goroutine `go p.pushToTopicQueue(...)` (L225) tidak pernah masuk `p.wg`, dan callback `time.AfterFunc(..., flushMediaGroup)` (L231) yang sudah telanjur fire tidak dibatalkan oleh `e.timer.Stop()`. Keduanya dapat memanggil `pushToTopicQueue` -> `p.wg.Add(1)` (L298) berbarengan dengan `p.wg.Wait()` ketika counter `0`, menyebabkan Go runtime panic (`sync: WaitGroup is reused before previous Wait has returned`).
- **Fix Spec:**
  1. Tambahkan `stopping bool` di `Poller` (dilindungi `p.mu`).
  2. Set `p.stopping = true` di dalam `stopMediaGroups()` di bawah `p.mu` sebelum stop timer dan sebelum `p.wg.Wait()`.
  3. Di `bufferMediaGroup()`, `pushToTopicQueue()`, `enqueueMessage()` (cabang `fastStop`), dan `dispatchOne()` (L327), guard setiap `p.wg.Add(1)` di bawah `p.mu` dengan `if p.stopping { return }`.
  4. Hindari spawn untracked goroutine di L225: atau track di `p.wg` sebelum spawn di bawah `p.mu`.

### C4. Gap Race `/agy stop` di `acquireSessionLocked`
- **Lokasi:** `internal/router/dispatcher.go:847-866`
- **Bukti:**
  - `acquireSessionLocked` melepas `d.mu.Unlock()` di L852 setelah menghapus `d.spawning[key]`, lalu baru mengambil lock lagi di L864 untuk mengisi `d.streams[key] = created`.
  - Jika `/agy stop` (fast-stop goroutine) masuk di celah L852..L864, `stopTopic` melihat `d.spawning[key] == nil` dan `d.streams[key] == nil`, lalu membalas **"Tidak ada proses AGY aktif."** tepat sebelum sesi baru dimasukkan ke `d.streams[key]` dan mengeksekusi prompt!
- **Fix Spec:**
  - Satukan pengecekan `entry.stopped`, penghapusan `d.spawning[key]`, dan pendaftaran `d.streams[key] = created` ke dalam **satu** blok `d.mu.Lock() ... d.mu.Unlock()` tanpa celah unlock di tengah (lakukan `log.Printf` di luar lock).

---

## Detail Temuan P1 (High)

### H1. Data Race pada `s.SessionID` di `acp.Session`
- **Lokasi:** `internal/acp/session.go:155, 217, 254, 490`
- **Bukti:** `readStdout` berjalan paralel sejak L155; `initSession` menulis `s.SessionID = sid` di L490 tanpa `s.mu`, sementara `readStdout` (L217) dan `replyUnsupported` (L254) membaca `s.SessionID` tanpa `s.mu`.
- **Fix Spec:** Tambahkan helper `s.sessionID()` yang membaca `s.SessionID` di bawah `s.mu`, proteksi write di L490 dengan `s.mu`, dan gunakan `s.sessionID()` di L217, L254, L494.

### H2. False-Resolve Eskalasi Daily Assistant Lintas Grup/Topik (Terbukti di Live DB!)
- **Lokasi:** `internal/router/dispatcher.go:236-238`, `/home/agentops/.hermes/scripts/da-evening-escalation.py:61-65`
- **Bukti Empiris Live DB (`2026-12-08 16:52 WIB`):**
  ```text
  kv keys: ['last_user_msg_ts', 'last_user_msg_ts:-1004325835124', 'telegram_update_offset']
  ```
  `last_user_msg_ts` global terisi dari aktivitas chat di grup Sketchbook (`-1004325835124:2`). Karena `da-evening-escalation.py:61` mengecek `(f"last_user_msg_ts:{CHAT_ID}", "last_user_msg_ts")`, setiap kali Owner chat di Sketchbook setelah check-in malam jam 19:30 WIB, eskalasi Daily Assistant (`-1004421355449:5`) akan langsung auto-resolve `"answered"` dan bungkam.
- **Fix Spec:**
  1. Di `dispatcher.go`: simpan `last_user_msg_ts:<chat>:<thread>` (dan `last_user_msg_ts:<chat>`) **hanya** untuk pesan percakapan nyata (setelah melewati cek slash-command dan bukan control command `/agy status/model/usage/on/off/stop/new/sessions/help`).
  2. Di `da-evening-escalation.py:61-83`: cek **hanya** `f"last_user_msg_ts:{CHAT_ID}:{THREAD_ID}"` (`last_user_msg_ts:-1004421355449:5`); hapus fallback ke `"last_user_msg_ts"` global.

### H3. Tombol Inline Keyboard Daily Assistant Tidak Hilang Saat Klik `✅ Selesai`
- **Lokasi:** `internal/cron/callback.go:151-156`, `internal/telegram/client.go:364-366`, `/home/agentops/.hermes/scripts/da-task-action.py:110-113`
- **Bukti:** `da-task-action.py` mengembalikan `"inline_keyboard": null` untuk `verb == "done"`. Di `callback.go:152-156`, `markup` dibiarkan `nil`, sehingga `EditMessageRaw` tidak menyertakan field `reply_markup`. Di Telegram Bot API, menghilangkan `reply_markup` mempertahankan tombol lama tetap aktif di pesan!
- **Fix Spec:** Di `callback.go:151-158`, saat `len(newKeyboard) == 0`, kirim `markup = map[string]any{"inline_keyboard": [][]any{}}` (konsisten dengan L165).

### H4. `s.supersededIDs` Tidak Di-Clear Saat Turn Aktif Selesai (Progress Bubble Bisa Mati Permanen)
- **Lokasi:** `internal/acp/session.go:296-343`
- **Bukti:** Saat steer, `old.rpcID` masuk `s.supersededIDs`. Jika suatu saat response RPC untuk `old.rpcID` terlewat/tidak dikirim oleh server ACP (misal rapid double-steer), turn terbaru tetap bisa selesai lewat L306-343, tetapi `s.supersededIDs` tidak pernah dibersihkan. Akibatnya pada **semua turn berikutnya di sesi tersebut**, `len(s.supersededIDs) > 0` selalu `true` sehingga seluruh `EventProgress` tertahan di `preProgress` dan live tool progress bubble mati total.
- **Fix Spec:** Di `session.go:308` (saat `s.active.rpcID == parsed.RPCID` selesai), hapus semua key `id <= parsed.RPCID` dari `s.supersededIDs`.

### H5. Kirim Media / Reply dengan Caption `/agy` Saja Dibuang & Dibalas `HelpText`
- **Lokasi:** `internal/router/dispatcher.go:279-295`
- **Bukti:** Saat mode `/agy off`, jika Owner mengirim foto/PDF dengan caption `/agy` (tanpa teks tambahan), atau reply ke sebuah pesan lalu mengetik `/agy`, `StripAgyCommand("/agy")` menghasilkan `""` -> `ParseCommand("")` menghasilkan `ActionHelp` -> L290 membalas `HelpText` dan membuang lampiran/reply.
- **Fix Spec:** Jika `rawCmd == ""` (bukan eksplisit `/agy help`) dan (`msg.HasMedia()` atau ada explicit `ReplyToMessage` selain root topic), perlakukan sebagai `ActionPrompt` agar media/reply tetap dikirim ke AGY.

### H6. Cron One-Shot Missed Reload Race & Silent Error di `da_run.py`
- **Lokasi:** `internal/cron/runner.go:308-361`, `/home/agentops/.hermes/skills/productivity/daily-assistant/scripts/da_run.py:647-656`, `/home/agentops/.hermes/scripts/da-task-action.py:131-142`
- **Bukti:**
  - `markOnceCompleted` (L353-358) menimpa `r.lastMod`/`r.lastSize` dengan hasil tulisannya sendiri. Jika `agy-tg cron create` baru saja menambahkan job lain sebelum `markOnceCompleted` memperoleh `.jobs.lock`, tick `reconcileLoop` berikutnya tidak melihat perubahan mtime/size dan melewatkan job baru tersebut. Selain itu `r.jobSignatures[jobID]` tidak dihapus.
  - `da_run.py:655` menggunakan `check=False`, sehingga kegagalan `agy-tg cron create` tidak masuk handler `except` (L657) dan ledger tetap ditulis `"status": "sent"`.
- **Fix Spec:**
  1. Hapus update `r.lastMod`/`r.lastSize` dari `markOnceCompleted` (biarkan `reconcileLoop` berikutnya membaca ulang 1x) dan hapus `delete(r.jobSignatures, jobID)` setelah `once` selesai.
  2. Di `da_run.py:647-656`, periksa `res.returncode != 0` lalu raise `RuntimeError` agar ledger tercatat `"ambiguous"`.
  3. Di `da-task-action.py:131-142`, cetak warning ke `sys.stderr` bila `res.returncode != 0`.

### H7. Subprocess Cron/Callback Tanpa Process Group Kill & Flag `--repeat` Diabaikan Total
- **Lokasi:** `internal/cron/runner.go:57-76, 141-147, 408-433`, `internal/cron/callback.go:94-107`, `internal/cron/create.go:294-296, 330`
- **Bukti:**
  - `exec.CommandContext` di `runner.go:413-415` dan `callback.go:96` tidak menyetel `SysProcAttr: &syscall.SysProcAttr{Setpgid: true}` maupun `cmd.Cancel` -> `syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL)`. Saat script `bash` cron yang spawn `python3`/`ssh` mencapai timeout 5 menit, hanya `bash` induk yang dibunuh sementara child terus hidup menahan pipe stdout/stderr terbuka!
  - `create.go` mendukung `--repeat N` dan menulis `"repeat": {"times": N, "completed": 0}`, tetapi `runner.go` tidak membaca/memperbarui `repeat.times` maupun `repeat.completed`, sehingga job `--repeat N` akan berjalan tanpa batas!
- **Fix Spec:**
  1. Tambahkan `SysProcAttr: &syscall.SysProcAttr{Setpgid: true}`, `cmd.Cancel = func() error { return syscall.Kill(-cmd.Process.Pid, syscall.SIGKILL) }`, dan `cmd.WaitDelay = 3 * time.Second` pada `runner.go` dan `callback.go`.
  2. Parse `Repeat` (`Times *int`, `Completed int`) di `Job`; setelah eksekusi job dengan `Times != nil && *Times > 0`, increment `completed` dan matikan (`enabled: false, state: "completed"`) saat `completed >= *Times` (serta skip di `LoadJobs` jika sudah tercapai).

### H8. `sendDocumentOnce` File Close-While-Read Race & `callback.go` Unbounded/Unredacted
- **Lokasi:** `internal/telegram/client.go:438-491`, `internal/cron/callback.go:104-106, 131-141`
- **Bukti:**
  - `sendDocumentOnce` menaruh `defer f.Close()` di fungsi luar sementara goroutine writer (L449-469) menjalankan `io.Copy(part, f)`. Bila `c.upload.Do(req)` return dini/dibatalkan, `f.Close()` berjalan saat goroutine masih membaca `f`.
  - `callback.go:104-106` masih memakai `bytes.Buffer` unbounded (bukan `cappedBuffer` 512 KiB), `errMsg = errMsg[:80]` memotong byte mentah (rawan belah UTF-8), dan mengirim `stderr` ke Telegram `AnswerCallbackQuery` tanpa `acp.RedactSensitive`.
- **Fix Spec:**
  1. Di `client.go`: tutup `f` di dalam goroutine writer (`defer f.Close()`), tutup `pr` sebelum menunggu `<-writerDone` agar goroutine pasti selesai sebelum `sendDocumentOnce` return.
  2. Di `callback.go`: ganti `bytes.Buffer` dengan `&cappedBuffer{limit: maxCronOutputBytes}`, redact `errMsg` dengan `acp.RedactSensitive`, dan potong berdasarkan `[]rune` (maks 80 rune).

---

## Detail Temuan P2 (Medium)

### M1. Graceful Restart (`SIGTERM`) Menandai Job `"failed"` + Spam Telegram & Cron Tidak Ditunggu
- **Lokasi:** `internal/router/dispatcher.go:592-594, 691-704`, `cmd/agy-tg/main.go:131-150`
- **Bukti:** Saat `SIGTERM`, `waitTurn` keluar via `ctx.Done()` atau `TurnError` (karena `Shutdown()` memanggil `Kill()` tanpa `StopByUser`), lalu mencatat job `"failed"` di SQLite dan mengirim pesan error ke Telegram via `flushCtx`. Selain itu `main.go` tidak menunggu goroutine `cron.Runner` selesai (`<-stopCtx.Done()`) sebelum exit.
- **Fix Spec:**
  1. Di `waitTurn`: jika `ctx.Err() != nil`, tandai job `"interrupted"` (bukan `"failed"`), log cleanly, dan jangan kirim spam `"Koneksi AGY terputus."` ke Telegram.
  2. Di `cron.Runner`: expose `Wait()` (atau kembalikan channel `done` dari `Start`) dan tunggu di `main.go` (misal bounded `5s`) sebelum `store.Close()` dan exit.

### M2. Celah Redaction: URL Bot Token Telegram, Cron Stderr, dan ACP `initialize` Error
- **Lokasi:** `internal/acp/redact.go:76-118`, `internal/cron/runner.go:437`, `internal/acp/session.go:452-457`
- **Bukti:**
  - `https://api.telegram.org/bot123456789:AAHxxx.../sendMessage` atau `/file/bot123456789:AAHxxx...` lolos 100% dari `RedactSensitive` karena diawali `https://`.
  - `runner.go:437` mencetak `stderr.String()` mentah ke journal tanpa `acp.RedactSensitive`.
  - `session.go:456` mengembalikan error `initialize` tanpa `RedactSensitive`.
- **Fix Spec:**
  1. Tambah regex `reTelegramBotURL = regexp.MustCompile(\`/bot\d{6,}:[A-Za-z0-9_-]{20,}\`)` -> ganti `"/bot[REDACTED]"` di `redact.go`.
  2. Redact + batasi panjang (misal 512 rune) log stderr di `runner.go:437`; redact error `initialize` di `session.go:456`.

### M3. ACP `drainStderr` Unbounded, Pre-Barrier `ToolCallID`, Stale `once` Spam, & Non-Atomic Heartbeat
- **Lokasi:** `internal/acp/session.go:175, 300, 360-365`, `internal/cron/runner.go:268-272, 386-393`
- **Fix Spec:**
  1. Ganti `br.ReadString('\n')` di `drainStderr` dengan `readLineCapped(br, 64*1024)`.
  2. Simpan `preToolIDs []string` saat buffer `preProgress` (L360-365) dan masukkan ke `s.retiredToolIDs` saat `preProgress` dibuang (L300).
  3. Di `runner.go:268-272`, simpan stale `once` job di `r.jobSignatures` (atau tandai `enabled: false, state: "missed"`) agar tidak spam log tiap `jobs.json` berubah.
  4. Di `runner.go:386-393`, tulis `ticker_heartbeat` & `ticker_last_success` via temp file + `os.Rename` agar atomic.

### M4. `MarkdownToHTML`/`SplitText` Edge Cases & Poller Queue Head-of-Line Blocking
- **Lokasi:** `internal/telegram/format.go:17, 140, 177-191`, `internal/telegram/poller.go:313-316`
- **Bukti:**
  - `reItalic` (L17) merusak teks non-italic yang punya dua bintang dalam satu baris seperti `cek *.go dan *.md` menjadi `cek <i>.go dan </i>.md` (menghapus `*`).
  - `SplitText` (L177, L191) menjalankan `TrimSpace` / `TrimLeft(..., " \n")` sehingga menghapus indentasi awal baris pada lanjutan code block Python/YAML; L140 juga belum mengurangi 4 rune penutup `"\n```"`.
  - `poller.go:314`: `ch <- msg` blocking pada `topicQueues` (cap 64); jika 1 topik macet & penuh, seluruh loop `Poller.Run` (termasuk topik lain & `/agy stop`) ikut membeku.
- **Fix Spec:**
  1. Perketat `reItalic` (atau pastikan `*` pembuka berada di awal baris/setelah whitespace/tanda baca pembuka dan `*` penutup tidak diikuti alfanumerik) sehingga `*.go dan *.md` tidak termakan.
  2. Di `SplitText`, saat `inFence == true`, jangan `TrimLeft` spasi indentasi (hanya trim newline `\n` berlebih), dan kurangi 4 rune closing `"\n```"` pada `effLimit`.
  3. Di `poller.go:313-316`, gunakan non-blocking `select` dengan fallback goroutine/warning (atau timeout singkat) agar 1 topik tidak pernah memblokir loop `Poller.Run`.

### M5. Default `AGY_TG_RUNTIME_DIR` Masih di Folder Legacy
- **Lokasi:** `internal/config/config.go:58`, `systemd/agy-tg.service`
- **Bukti:** Default fallback masih `~/.hermes/agy-telegram-router/runtime` dan `systemd/agy-tg.service` belum mengekspor `AGY_TG_DB_PATH`.
- **Fix Spec:** Saat migrasi DB (sebelum hapus `agy-telegram-router/`), ubah default ke `~/.hermes/agy-tg/runtime`, ekspor eksplisit `AGY_TG_RUNTIME_DIR` & `AGY_TG_DB_PATH` di `agy-tg.service`, checkpoint WAL, dan pindahkan `sessions.sqlite` secara aman. *(Jangan ubah default live sebelum file DB benar-benar dimigrasi agar tidak membuat DB kosong!)*

---

## Detail Temuan P3 (Low)

### L1. Whitespace Parsing & Fallback Reply Media
1. `internal/router/commands.go:70-75`: `strings.HasPrefix(lower, "model ")` / `"resume "` gagal jika pemisahnya newline/tab (misal `/agy model\nneon`). Gunakan pemisahan token whitespace pertama (`strings.IndexAny(text, " \t\r\n")`).
2. `internal/router/dispatcher.go:710-713`: `handleFallback` sudah menolak `msg.HasMedia()`, tapi jika Owner reply teks ke pesan media lama saat `/agy off`, `buildPromptText` tetap mengunduh media reply dan mengirim path lokal ke 9Router text-only. Tambahkan parameter `includeMedia bool` pada `buildPromptText` (`false` untuk `handleFallback`).

### L2. Konsistensi Minor
1. `internal/hook/session_start.go:22` & `~/.gemini/config/plugins/ujang-persona/rules/AGENTS.md:16`: update referensi DB `session_search` pasca migrasi `sessions.sqlite`.
2. `internal/telegram/client.go:527`: gunakan `c.upload.Do(req)` (3m) pada `DownloadMedia` alih-alih `c.http.Do(req)` (60s).
3. `internal/router/usage.go:24-26`: gunakan capped buffer (512 KiB).
4. `internal/telegram/progress.go:115-166`: rapikan window unlock/re-lock di `AddLine` agar aman di bawah concurrent caller.

### L3. Retention Pruning SQLite & Coverage `cmd/agy-tg`
1. `internal/state/sqlite.go`: tambahkan helper opsional `PruneOld(keepDays int)` (atau batas jumlah baris `processed`/`jobs`) yang dipanggil periodik agar DB tetap ramping jangka panjang. *(Catatan: tabel `processed`/`jobs` saat ini belum punya kolom `created_at`, jadi bisa pruning by `rowid` menjaga N baris terbaru misal 10.000 baris tanpa migrasi schema yang mematahkan kompatibilitas.)*
2. `cmd/agy-tg/main_test.go`: tambahkan test langsung terhadap helper `runCheck`/`runCron` (atau extract testable function) agar coverage `cmd/agy-tg` tidak `0.0%`.

---

## Status Ekosistem & Pre-Deletion Checklist (`~4.32 GB` Legacy Stack)

Hasil inspeksi `2026-12-08 16:52 WIB`:
- **Active Cron Jobs (`jobs.json`, 5 enabled):** `autopush-sketchbook-hourly`, `da-morning.sh`, `da-evening.sh`, `da-task-reminders.sh`, `dalang_tick.py` -> **0 ketergantungan pada `hermes-agent/venv`**. Wajib pertahankan `~/.hermes/plugins/dalang/`.
- **Systemd User Units:** `agy-tg.service` `active (running)` (`PID 1654336`); seluruh unit lama (`hermes-gateway*.service`, `agy-telegram-router.service`) sudah `disabled` dan tidak berjalan. *(FYI di luar scope: `agy-kanban-worker.service` terlihat `activating auto-restart`.)*
- **Live SQLite (`~/.hermes/agy-telegram-router/runtime/sessions.sqlite`):** `52K` DB + `157K` WAL (`sessions=4`, `active=2`, `topics=3`, `processed=137`, `jobs=115`, `kv=3`).
- **Pre-Deletion Blockers (wajib berurutan):**
  1. Implementasi + verifikasi `v0.0.9` (semua C1-C4, H1-H8, M1-M4, L1-L3).
  2. Migrasi `sessions.sqlite` (WAL checkpoint + copy + verifikasi row count) ke `~/.hermes/agy-tg/runtime/sessions.sqlite` + update M5 (`config.go` & `agy-tg.service`).
  3. Pertahankan `~/.hermes/plugins/dalang/`. Baru setelah itu aman menghapus `~/.hermes/hermes-agent/` & `~/.hermes/agy-telegram-router/` atas izin Owner.

---

## Daftar Unit Test Wajib untuk `v0.0.9` (Hydrogen Acceptance Criteria)

1. **C1 (`router_test.go`):** Pesan `/home/agentops/.hermes/agy-tg/README.md cek ini` dan `/plan coba` di mode sticky ON diteruskan ke AGY (tidak di-drop); `/help` dan `/new` tetap tertangani sesuai aturan.
2. **C2 (`router_test.go`):** `/agy new` atau `/agy resume` yang dikirim tepat saat `bubble.Finalize` Turn 1 berlangsung tidak ditimpa balik oleh `sess.SessionID` lama.
3. **C3 (`telegram_test.go`):** Shutdown `Poller.Run` saat `mediaGroup` timer/flush concurrent berjalan di bawah `-race` (0 panic, 0 race).
4. **C4 (`router_test.go`):** `/agy stop` saat `SpawnAndOpen` hampir selesai tidak membalas `"Tidak ada proses AGY aktif."` dan tidak meninggalkan sesi berjalan.
5. **H1, H4, M2, M3 (`acp_test.go`):**
   - Race test `SpawnAndOpen` dengan `EventServerRequest`/oversized line dini (`-race`).
   - Double-steer / missing superseded RPC response -> `s.supersededIDs` ter-clear saat turn aktif selesai dan live progress bubble turn berikutnya tetap jalan.
   - `RedactSensitive` menyensor `https://api.telegram.org/bot123456789:AAHxxxxxxxxxxxxxxxxxxxx/sendMessage`.
   - `drainStderr` >64 KiB aman; pre-barrier `toolCallId` ikut ter-retire.
6. **H2 (`router_test.go` + Python test):** `last_user_msg_ts:<chat>:<thread>` hanya ditulis untuk pesan non-command; `da-evening-escalation.py` TIDAK auto-resolve saat `last_user_msg_ts` atau chat Sketchbook `-1004325835124:2` lebih baru, tetapi auto-resolve saat `last_user_msg_ts:-1004421355449:5` lebih baru.
7. **H3, H6, H7, H8 (`runner_test.go` + `telegram_test.go` + Python test):**
   - `CallbackHandler` untuk `verb=done` (`inline_keyboard: null`) mengirim `inline_keyboard: []` (bukan `nil`) ke `EditMessageRaw`, stderr >512 KiB ter-cap + ter-redact + UTF-8 safe.
   - `markOnceCompleted` tidak mem-bypass deteksi job baru dan membersihkan `jobSignatures`.
   - Cron job dengan `repeat.times = 2` berhenti dan `enabled: false` setelah 2x eksekusi; timeout cron membunuh seluruh process group (child tidak orphan).
   - `sendDocumentOnce` dibatalkan di tengah upload di bawah `-race` (0 race / leak).
   - `da_run.py` menandai ledger `"ambiguous"` bila `agy-tg cron create` exit non-zero.
8. **M1, M4, L1 (`router_test.go`, `telegram_test.go`):**
   - `SIGTERM` saat turn aktif menandai job `"interrupted"` (bukan `"failed"`) dan tidak spam `"Koneksi AGY terputus."`.
   - `MarkdownToHTML("cek *.go dan *.md")` mempertahankan `*` utuh; `SplitText` mempertahankan indentasi code block Python/YAML dan selalu `<= limit`.
   - `ParseCommand("model\nneon high")` dan `ParseCommand("resume\t2")` sukses.

### Gate Verifikasi Wajib Sebelum Reload Live
```bash
export PATH="/home/agentops/.hermes/go-toolchain/go/bin:$PATH"
export GOPATH="/home/agentops/.hermes/go-toolchain/gopath"
export GOCACHE="/home/agentops/.hermes/go-toolchain/gocache"
cd /home/agentops/.hermes/agy-tg
go vet ./...
go test -race -cover -count=1 ./...
go test -race -v -count=1 -tags=smoke ./tests/...
python3 -m unittest discover -s /home/agentops/.hermes/skills/productivity/daily-assistant/tests -p "test_*.py"
```
*(Gunakan jeda reload minimal `--on-active=8s` agar balasan turn terakhir terkirim ke Telegram sebelum `agy-tg.service` restart.)*
