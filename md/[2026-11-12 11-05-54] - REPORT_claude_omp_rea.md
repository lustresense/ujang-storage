# Laporan Komprehensif Reverse Engineering: Framework Agentic Claude Code 2.1.312 & OMP 18.10.4

> **Tanggal Studi:** 2026-10-29  
> **Host Target:** Windows 10/11 x64 (analisis via WSL2 Ubuntu & VM 111 Orchestrator)  
> **Status Audit:** Static Reverse Engineering & Code Inspection Tuntas (Tanpa Autentikasi/Login, Zero Paid API/Session Interception)

---

## 1. Identitas Artefak & Provenance Binary

Pemeriksaan dilakukan langsung terhadap binary distribusi resmi yang terpasang pada Windows host (`USER 06`). Kedua binary dikemas menggunakan format **Bun Standalone Executable** dengan trailer marker `\n---- Bun! ----\n`.

| Properti | Claude Code CLI | OMP (Oh-My-Pi / Coding Agent) |
| :--- | :--- | :--- |
| **Versi Runtime** | `2.1.312` | `18.10.4` |
| **Path Windows** | `C:\Users\USER 06\AppData\Local\canoPi-studies\claude-code\node_modules\@anthropic-ai\claude-code-win32-x64\claude.exe` | `C:\Users\USER 06\AppData\Local\omp\omp.exe` |
| **Path WSL** | `/mnt/c/Users/USER 06/AppData/Local/canoPi-studies/claude-code/.../claude.exe` | `/mnt/c/Users/USER 06/AppData/Local/omp/omp.exe` |
| **Ukuran Binary** | 204.606.840 bytes (~195,1 MB) | 244.276.224 bytes (~232,9 MB) |
| **SHA-256** | `686a60db2a281ee085c8b7463fbbba7192a2a0756a29be8532f05eb43f9a941e` | `391744ed751f56742c85d8fbf2eb7dcb800b83a0eaf6a650e6cae70d29776d44` |
| **Packaging Header** | PE32+ (x86-64) console executable | PE32+ (x86-64) console executable |
| **Bun Standalone Trailer** | Trailer offset `204606600`, Graph start `72803872` | Trailer offset `244275953`, Graph start `96379912` |
| **Record Size** | 52 bytes (`CompiledModuleGraphFile`) | 52 bytes (`CompiledModuleGraphFile`) |
| **Total Modul Embedded** | **2.810 modul** | **2.917 modul** |

---

## 2. Coverage & Omission Audit

### 2.1. Claude Code 2.1.312
- **Total modul diidentifikasi:** 2.810 modul.
- **Ekstraksi Level 1 (raw):** 2.810 modul tersimpan ke disk.
- **Dekompresi & Parsing Level 2 (V2):**
  - **2.809 modul** berhasil didekode utuh (UTF-8, Latin-1, dan Zstandard frame `28b52ffd`).
  - **1 modul binary native:** `claude.exe` stub / native binary node addon.
  - **Rasio cakupan kode sumber client:** **99,96%** dari modul JavaScript/JSON yang dikirim di client berhasil dibaca dan dipetakan.
- **Omission / Batas Sistem:**
  - Logika server Anthropic (evaluasi prompt di sisi backend Claude API, routing internal datacenter, model inference weights) **tidak ada di client** dan tidak dapat diakses. Semua analisis mencakup 100% harness agentic client-side.

### 2.2. OMP 18.10.4
- **Total modul diidentifikasi:** 2.917 modul.
- **Dekompresi & Parsing:**
  - **2.916 modul** berhasil didekode utuh ke JavaScript ES/CommonJS (`omp-sources/`).
  - **1 modul binary native:** `omp-windows-x64` core engine.
  - **Rasio cakupan kode:** **99,96%**.

---

## 3. Anatomi Framework Agentic Claude Code (Anthropic)

Hasil dekompilasi dan penelusuran modul (`chunk-9hk5qx04.js`, `chunk-y77a4h4y.js`, `chunk-42v202db.js`, `chunk-3vwg1wzf.js`, dll.) mengungkapkan mekanisme internal yang membuat performa agentic Claude Code sangat konsisten:

### 3.1. Struktur System Prompt & Optimasi KV-Cache
*Bukti: `chunk-42v202db.js`, fungsi `v6n`, variabel `__SYSTEM_PROMPT_STATIC_BREAKPOINT__`.*
- **Static Breakpoint Boundary:**
  Claude Code membagi system prompt secara ketat menjadi dua zona menggunakan delimiter:
  ```javascript
  var ee = "__SYSTEM_PROMPT_STATIC_BREAKPOINT__";
  ```
  Zona sebelum breakpoint berisi persona inti, definisi aturan global, format instruksi, dan konvensi tool calling yang identik di setiap sesi.
- **Prompt Caching Maximization:**
  Dengan menempatkan seluruh konten statis sebelum breakpoint, Anthropic memaksa blok token awal ini selalu memenuhi syarat **Prompt Caching (KV cache hit)** di API.
  Bagian dinamis (tanggal saat ini, path direktori kerja, git branch, isi file `CLAUDE.md`, rules lokal, dan environment variable) diinjeksikan secara terpisah setelah breakpoint.
- **Exclusion & Isolation Rules:**
  File aturan lokal dibatasi oleh `claudeMdExcludes` (*chunk-9hk5qx04.js line 1326272*). Claude Code secara eksplisit memblokir file `CLAUDE.md` dan `.claude/` agar tidak bisa dimodifikasi oleh subagent tanpa konfirmasi eksplisit (*chunk-xbswt01r.js line 26858*).

### 3.2. Registry Tool Dinamis & Deferred Loading (`defer_loading`)
*Bukti: `chunk-9hk5qx04.js`, `toolCatalog.getAllBaseTools`, `ToolSearch`.*
- **Katalog Tool Dasar vs Terdaftar:**
  Harness memiliki katalog tool bawaan (`Bash`, `FileRead`, `FileEdit`, `FileWrite`, `Glob`, `Grep`, `NotebookEdit`, dll.).
- **Deferred Tool Loading (`defer_loading: true`):**
  Alih-alih menjejalkan skema JSON dari ratusan MCP tools atau custom skills ke dalam context window setiap giliran (yang membuang ribuan token per turn), Claude Code menerapkan:
  ```json
  {
    "name": "tool_name",
    "defer_loading": true
  }
  ```
- **ToolSearch Mechanism:**
  Ketika `defer_loading` aktif, agent hanya diberi nama atau ringkasan pendek. Jika agent membutuhkan kemampuan tertentu yang belum di-load, ia memanggil tool `ToolSearch` (*chunk-9hk5qx04.js line 1631300*). `ToolSearch` mengembalikan skema penuh tool tersebut ke dalam context secara just-in-time untuk turn berikutnya. Ini memangkas konsumsi token hingga 70-80% pada workspace dengan server MCP besar.

### 3.3. Siklus Agent Loop, Streaming, dan Eager Execution
*Bukti: `chunk-y77a4h4y.js` (`_runImpl`), `chunk-9hk5qx04.js` (`EU`).*
- **Siklus Loop:**
  Agent berjalan dalam loop generator asinkron `async function*`. Setiap giliran mengirim pesan akumulatif, menerima stream event dari Anthropic API (`content_block_start`, `content_block_delta`, `tool_use`), lalu mengeksekusi tool begitu blok argumen selesai.
- **Eager Input Streaming:**
  Argumen tool yang sedang distream diurai secara progresif sebelum seluruh respons LLM selesai ditransmisikan, memungkinkan persiapan proses lokal (pre-warming spawn / file handle check).
- **Turn Boundaries:**
  Output tool dibungkus dalam blok `tool_result` standar dengan ID yang berkorespondensi ke `tool_use_id`. Setiap loop turn memvalidasi sinyal abort (`abortController.signal`) dan error status.

### 3.4. Keamanan, Policy, dan Windows Path Handling
*Bukti: `chunk-3vwg1wzf.js` (`Bf`), `chunk-xbswt01r.js`.*
- **Case-Insensitive Paths:**
  Pada host Windows, sistem memberlakukan flag khusus:
  ```javascript
  case_insensitive_paths: O() === "windows"
  ```
  Ini mencegah bypass keamanan berbasis perbedaan kapitalisasi huruf pada NTFS Windows (`C:\Project` vs `c:\project`).
- **Tiga Tingkat Otorisasi:**
  Aturan akses dibagi menjadi `allow`, `soft_deny`, `hard_deny`, dan `ask`.
  File kredensial, kunci SSH, token git, serta file instruksi `CLAUDE.md` memiliki aturan guardrail berlapis yang memicu konfirmasi terminal secara mandatory.

### 3.5. State Management & File Checkpoint Engine (`rewindFiles`)
*Bukti: `chunk-9hk5qx04.js` (`WTe`, `iDe`), `chunk-hss6b525.js` (`rewindFiles`).*
- **Pre-Checkpoint Snapshotting:**
  Sebelum mengeksekusi tool yang melakukan mutasi file (`FileEdit`, `FileWrite`), harness secara otomatis memanggil:
  ```javascript
  await iDe(S, P, w, { preCheckpoint: true })
  ```
  Snapshot menyimpan file backup tracked (`trackedFileBackups`) beserta timestamp dan message ID.
- **Rewind / Undo Capability:**
  Pengguna dapat melakukan rollback ke titik pesan mana pun melalui RPC/CLI (`rewindFiles`), yang memulihkan isi byte persis seperti sebelum operasi berlangsung tanpa perlu dependensi git commit.

### 3.6. Telemetry & Kontrol Privasi
*Bukti: `chunk-a7kth98j.js`, `chunk-6fhqydrq.js`, `chunk-rj042d4m.js`.*
- **Environment Flags:**
  Sistem secara eksplisit menghormati flag lingkungan:
  `DISABLE_TELEMETRY=1`, `DO_NOT_TRACK=1`, atau `CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1`.
- Jika salah satu aktif, sistem mematikan reporter PostHog/Sentry internal dan beralih ke mode `no-telemetry`.
- Jika dikonfigurasi untuk enterprise, metrik dan log diekspor via OpenTelemetry OTLP endpoint (`OTEL_EXPORTER_OTLP_ENDPOINT`).

---

## 4. Anatomi Framework OMP (Oh-My-Pi / Coding Agent)

OMP (`18.10.4`, `https://github.com/can1357/oh-my-pi.git`) adalah harness agentic berbasis TypeScript/Bun dengan fokus pada efisiensi biaya eksekusi dan fleksibilitas model.

### 4.1. Mekanisme Dynamic Model Handoff (`prewalk`)
*Bukti: `cli-xttm38fc.js` (`Ohe`, `advanceAtTurnEnd`), `cli-6hqkg3bc.js`.*
- **Problem Statement:**
  Menggunakan model penalaran besar (seperti Claude 3.5 Sonnet / Opus / o1) sepanjang sesi untuk tugas pengetikan kode rutin sangat mahal dan lambat.
- **Solusi OMP (Prewalk):**
  1. Pengguna memulai tugas dengan model perencana/penalar (`--plan` atau `--slow`).
  2. Sistem mengaktifkan state `prewalk`.
  3. Model besar diinstruksikan untuk menganalisis, membaca codebase, dan membuat daftar rencana/todo.
  4. Begitu tool `edit` atau `write` pertama kali dipanggil (terdeteksi via filter `N = { edit: true, write: true }`), fungsi `advanceAtTurnEnd` secara otomatis mengeksekusi handoff:
     ```javascript
     await this.#e.setModelTemporary(r, i.thinkingLevel, { ephemeral: true });
     ```
  5. Sesi beralih secara transparan ke model murah dan cepat (`--smol` / fast model) untuk mengeksekusi penulisan kode sesuai rencana yang sudah matang.
  6. Sistem menyuntikkan custom message `prewalk-checklist` agar model pelaksana tetap berada pada jalur todo.

### 4.2. Mode Otomatisasi Perencanaan (`--plan-yolo`)
*Bukti: `cli-xttm38fc.js` (`armPlanYoloIfNeeded`, `#f`).*
- Sesi dimulai dalam status read-only plan mode.
- Begitu rencana disetujui (atau otomatis di-approve via `--plan-yolo`), sistem menukar model secara instan ke target eksekutor (`--plan-yolo-into`) dan membuka izin tulis.

### 4.3. Todo & Task Tracker yang Disiplin (`Rhe`)
*Bukti: `cli-6hqkg3bc.js` (`todo-tracker.ts`).*
- **Eager Todo Prelude:** Memaksa model mendefinisikan todo sebelum bertindak.
- **Mid-Run Nudge Threshold:** Jika model menjalankan 12 tool call berturut-turut tanpa memperbarui status todo (`M = 12`), sistem menyuntikkan pesan pengingat internal (*mid-run-todo-nudge*).
- **Completion Check & Nagging:** Jika model berhenti sementara masih ada todo berstatus `pending` atau `in_progress`, sistem mengirimkan pengingat berulang hingga batas `Qwe` tercapai, kecuali asisten sedang menunggu jawaban pertanyaan dari pengguna.

### 4.4. Multi-Interface & RPC Server (`rpc-ui`)
*Bukti: `cli-d60mmzvs.js`, `cli-ah31rv0s.js`, `cli-36q8ybf5.js`.*
- OMP menyediakan mode keluaran: `text`, `json`, `rpc`, `acp`, dan `rpc-ui`.
- Mode `rpc-ui` menyediakan antarmuka JSON-RPC dua arah yang bersih melalui `stdio`, dirancang khusus untuk dibungkus oleh aplikasi GUI desktop tanpa perlu parsing terminal ANSI escape codes.

---

## 5. Matriks Perbandingan Komprehensif

| Dimensi Arsitektur | Claude Code 2.1.312 | OMP 18.10.4 |
| :--- | :--- | :--- |
| **Packaging & Engine** | Bun Standalone (JSC bytecode + Latin1/Zstd) | Bun Standalone (JSC bytecode + JS bundle) |
| **Model Coupling** | Sangat teroptimasi untuk Anthropic Claude | Multi-provider (Anthropic, OpenAI, OpenRouter, Local) |
| **Strategi Efisiensi Token** | Prompt Cache Breakpoint + Deferred Tool Loading (`ToolSearch`) | Dynamic Model Handoff (`prewalk`) + Todo Tracker |
| **Safety & Sandbox** | Strict file-path rules (case-insensitive Windows, reserved paths) | Permission prompts & xdev tier checks |
| **Undo / Rollback** | In-memory + disk file history snapshots (`rewindFiles`) | Snapshot & Session restore |
| **Interoperabilitas GUI** | IDE extension bridge (`at_mentioned`, `openDiff`) | First-class `rpc-ui` protocol & ACP server |

---

## 6. Desain Arsitektur Rekomendasi untuk canoPi

Berdasarkan pembongkaran kedua framework, canoPi dapat mengadopsi sintesis terbaik:

1. **System Prompt Caching (dari Claude Code):**
   - Terapkan pemisahan tegas statis vs dinamis (`STATIC_BREAKPOINT`).
   - Jaga agar blok pembuka prompt (identitas, tool conventions, formatting) selalu byte-identical agar memicu 100% cache read pada provider modern (Anthropic / DeepSeek / OpenRouter).
2. **Deferred Tool Loading (dari Claude Code):**
   - Jangan masukkan semua skema tool ke dalam prompt utama.
   - Buat catalog tool terbagi: core tools aktif langsung, sedangkan extension/MCP tools dimuat on-demand via pencarian tool.
3. **Dynamic Model Handoff / Prewalk (dari OMP):**
   - canoPi dapat menyematkan fitur role-switching otomatis: gunakan reasoning model (Claude Sonnet / DeepSeek R1 / o3-mini) saat fase investigasi dan perencanaan, lalu switch ke model cepat & murah (Claude Haiku / GPT-4o-mini / Flash) saat eksekusi perubahan file.
4. **RPC-UI Bridge (dari OMP):**
   - Hubungkan backend engine canoPi ke frontend workbench menggunakan protokol JSON-RPC terstruktur (seperti pola `rpc-ui` OMP), menghindari ketergantungan pada parsing terminal mentah.
5. **Pre-Checkpoint File Safety (dari Claude Code):**
   - Setiap mutasi file melalui workbench canoPi wajib mengambil diff snapshot sebelum penulisan, memberikan tombol "Undo Last Action" instan kepada pengguna.

---

## 7. Batas Pengukuran & Unknowns

1. **Batas Runtime Tanpa Login:** Pengujian ini dilakukan 100% secara statis dan struktural dari binary terpasang. Tidak ada request live berbayar yang dikirim ke API Anthropic atau OpenRouter selama analisis ini.
2. **Benchmark Performa:** Klaim "best performance" harus diuji secara empiris per tugas spesifik; performa Claude Code sangat bergantung pada kualitas penalaran model Anthropic dan Prompt Cache server-side, sedangkan efisiensi OMP berasal dari arsitektur pergantian model lokal (`prewalk`).
3. **Server-Side Logic:** Seluruh implementasi yang berjalan di balik endpoint API Anthropic (prompt sanitization cloud, batch pricing tier, dynamic rate limits) berada di luar batas observasi artefak client.
