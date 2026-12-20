# canoPi Desktop — PRD Revision v0.0.3
## Post-REA Hybrid Engine Architecture: Claude Code 2.1.312 × OMP 18.10.4

> **Status Dokumen**: LIVING SPECIFICATION — AKTIF & OTORITATIF; Memvid primary memory selected, implementasi belum dimulai  
> **Basis Rilis**: canoPi v0.0.1 (`feature/v3-workbench-cm6`, HEAD `64117bb`)  
> **Target Versi**: `0.0.3` (Jalur `0.0.x`, **BUKAN** beta / 0.1.0; kenaikan ke beta hanya oleh Owner)  
> **Tanggal Pembaruan**: 2026-10-29  
> **Otoritas Grounding**: Studi artefak Claude Code/OMP terdahulu; inspeksi Memvid source commit `e6bd9f7b9c38cd8d5370fa0fc936ac1dcd751813`. Ekstraksi modul bukan bukti coverage perilaku 100%; klaim yang belum diuji bukan fakta runtime.  
> **File Identitas Aktif**: `docs/PRD_V0_0_3_HYBRID_ENGINE.md` (Menjadi rujukan tunggal aktif yang akan diperluas dengan integrasi repo eksternal)

---

## 1. Visi Produk & Filosofi Hybrid Engine

canoPi Desktop adalah platform aplikasi desktop terintegrasi berbasis **Tauri v2 + Rust + React 19 + CodeMirror 6 + Bun Engine** untuk orkestrasi AI coding agent lokal dengan antarmuka workbench berkinerja tinggi.

### 1.1 Masalah Fundamental Agentic Saat Ini
1. **Boros Token & TTFT Lambat:** Kebanyakan harness agentic generic mengirimkan ribuan token skema tool dan konteks sistem yang berubah-ubah di setiap turn, menghancurkan *KV-Cache hit rate* di sisi provider LLM dan memicu *context drift*.
2. **Kerapuhan Pemilihan Tool (Tool Fatigue):** Memberikan puluhan skema tool JSON secara bersamaan menurunkan akurasi model dalam memilih parameter yang tepat.
3. **Biaya Eksekusi Melambung:** Menggunakan model penalaran besar (seperti Claude 3.5 Sonnet atau o3-mini) sepanjang seluruh sesi pengetikan kode rutin sangat tidak ekonomis.
4. **Mutasi File Buta & Tanpa Safety Net:** Tool edit yang menulis ulang seluruh file rawan merusak struktur kode yang sudah ada, tanpa mekanisme undo instan selain riwayat git.

### 1.2 Doktrin "Kawinan" Arsitektur canoPi v0.0.3
Rancangan canoPi memadukan pola dari dua arsitektur acuan. Kelayakan perilaku dan performa tetap memerlukan acceptance:
- **Dari Claude Code (Anthropic):** Mengambil **Static Breakpoint KV-Caching**, **Deferred Tool Loading (`ToolSearch`)**, **Surgical Diffing dengan context validation**, dan **Pre-Checkpoint Automatic Snapshots (`rewindFiles`)**.
- **Dari OMP (Oh-My-Pi):** Mengambil **Dynamic Model Handoff (`prewalk`)**, **Proactive Todo & Task Tracker (`Rhe`)**, dan **Clean Stdio RPC Protocol (`--mode rpc-ui`)**.

---

## 2. Bukti Grounding Hasil Reverse Engineering (2026-10-29)

Tabel studi artefak terdahulu berikut merupakan petunjuk desain, bukan hasil benchmark atau jaminan perilaku lengkap. Source/fitur harus diverifikasi kembali saat implementasi:

```
====================================================================================================
DIMENSI ARSITEKTUR        CLAUDE CODE 2.1.312 (ANTHROPIC)             OMP 18.10.4 (OH-MY-PI)
====================================================================================================
Binary Target             claude.exe (204.606.840 B, SHA: 686a60db)  omp.exe (244.276.224 B, SHA: 391744ed)
Packaging Form            Bun Standalone (JSC Bytecode + Zstd/Latin1) Bun Standalone (JSC Bytecode + JS)
Total Modul Terekstrak    2.810 Modul                                 2.917 Modul
----------------------------------------------------------------------------------------------------
Prompt Boundary           chunk-42v202db.js:                          packages/coding-agent/src/prompts/
                          __SYSTEM_PROMPT_STATIC_BREAKPOINT__         Handlebars templates (dynamic)
                          (cache-hit belum diukur)      (rawan cache bust)
----------------------------------------------------------------------------------------------------
Tool Registration         chunk-9hk5qx04.js:1497547:                  cli-ah31rv0s.js:691326:
                          defer_loading: true + ToolSearch (1631300)  v.registerTool (Full Schema Dump)
                          (Context window bersih, 6 core tools)       (Seluruh tool dipush ke payload)
----------------------------------------------------------------------------------------------------
Model Execution Strategy  Single Model Flagship (Sonnet)              cli-xttm38fc.js:
                          sepanjang seluruh sesi kerja                advanceAtTurnEnd -> Prewalk Handoff
                                                                      (Auto-switch ke smol saat edit 1)
----------------------------------------------------------------------------------------------------
File Mutation & Safety    chunk-xbswt01r.js (Surgical Match)          cli-xttm38fc.js:
                          chunk-9hk5qx04.js:1366331 (preCheckpoint)  ast_edit / edit / write
                          rewindFiles per-message rollback            Snapshot sesi lokal
----------------------------------------------------------------------------------------------------
Desktop Transport         Ink TUI native / IDE Extension bridge       cli-d60mmzvs.js / cli-r99tan2a.js:
                          (at_mentioned, openDiff)                    --mode rpc-ui (Pure Stdio JSON-RPC)
====================================================================================================
```

---

## 3. Spesifikasi Detail Arsitektur Hybrid canoPi

### 3.1 Layer 1: Prompt Engineering & Deterministic KV-Caching (Adopsi Claude Code)

Harness engine canoPi membagi system prompt secara biner menggunakan delimiter strictly byte-matched:

```
[SYSTEM PROMPT CANOPI]
+------------------------------------------------------------------+
| ZONA 1: STATIC ANCHOR (Di atas STATIC_BREAKPOINT)                |
| - Byte-Identical di seluruh sesi, user, dan proyek               |
| - Identitas Agent: canoPi Architect & Implementation Engine      |
| - Protokol Tool Calling XML/JSON & Output Conventions            |
| - Surgical Edit Guidelines (old_string / new_string matching)    |
| - Invarian Keamanan: Deny paths, credential protections          |
+------------------------------------------------------------------+
====== __CANOPI_SYSTEM_PROMPT_STATIC_BREAKPOINT__ ======
+------------------------------------------------------------------+
| ZONA 2: DYNAMIC CONTEXT (Di bawah STATIC_BREAKPOINT)              |
| - Workdir / CWD Windows path                                     |
| - Waktu/Tanggal ISO & Zona Waktu                                 |
| - Git Status, Branch aktif, Head SHA                             |
| - Project Instructions (PROJECT.md / CANOPI.md)                  |
| - Active Model Tier (Plan Mode / Implementation Mode)            |
+------------------------------------------------------------------+
```

#### Target yang harus dibuktikan:
Prefix stabil dapat membantu caching bila adapter mengikuti API provider, TTL dan batas panjang yang berlaku. Delimiter internal bukan kontrol cache provider. Cache-hit, TTFT dan penghematan biaya belum diukur; tidak ada jaminan persentase/latensi pada revisi ini.

---

### 3.2 Layer 2: Tool Registry & Deferred Loading via `tool_search` (Adopsi Claude Code)

canoPi menolak skema dumping puluhan tool sekaligus. Tool dibagi menjadi dua kategori:

#### A. Core Active Tools (Selalu berada di context window):
1. `read_file(path, offset, limit)`: Baca berkas teks dengan penomoran baris.
2. `edit_file(path, old_string, new_string, replace_all)`: Surgical find-and-replace.
3. `write_file(path, content)`: Penulisan berkas baru atau overwrite total terotorisasi.
4. `bash(command, timeout)`: Eksekusi terminal scoped ke workdir.
5. `glob(pattern, path)`: Pencarian nama berkas cepat.
6. `grep(pattern, path, file_glob)`: Pencarian isi berkas berbasis regex ripgrep.
7. `tool_search(query, category)`: Menemukan dan memuat tool deferred.

#### B. Deferred Tools (`defer_loading: true`):
- Seluruh tool MCP eksternal (Database viewer, GitHub PR, Browser automation, Figma API, dll.) hanya diiklankan ke model dalam bentuk deklarasi ringkas 1 baris:
  ```json
  {
    "name": "mcp__github_create_issue",
    "description": "Create an issue in GitHub repository",
    "defer_loading": true
  }
  ```
- Jika model membutuhkan fungsionalitas tersebut, ia memanggil:
  `tool_search(query="github issue")`
- Engine merespons dengan skema JSON lengkap tool terkait, yang disuntikkan ke context turn berikutnya secara *just-in-time*.

---

### 3.3 Layer 3: Surgical Mutation Engine & Pre-Checkpoint Undo (Adopsi Claude Code)

#### 3.3.1 Kontrak Tool `edit_file`
Untuk menghindari kerusakan kode, tool edit canoPi memberlakukan aturan validasi ketat:
- **Unique Match Requirement:** `old_string` harus unik di dalam berkas.
- **Informative Error Feedback:**
  * Jika `old_string` ditemukan 0 kali:
    `"Error: old_string not found in file. Ensure exact whitespace and linebreaks match."`
  * Jika `old_string` ditemukan > 1 kali:
    `"Error: old_string matches 3 locations in file. Provide more surrounding context lines to disambiguate."`
  Model langsung memperbaiki target edit pada turn berikutnya tanpa membuang-buang token untuk membaca ulang seluruh file.

#### 3.3.2 Pre-Checkpoint Snapshotting Engine
Sebelum tool `edit_file` atau `write_file` mengeksekusi mutasi pada disk:
1. Engine mencatat hash SHA-256 dan konten byte lama dari berkas yang akan disentuh.
2. Disimpan ke struktur ring-buffer snapshot in-memory dan cache direktori temporer `.canopi/checkpoints/<turn_id>/`.
3. Event `checkpoint_created` dipancarkan ke antarmuka Tauri.
4. Pengguna dapat menekan tombol **"Undo Last Agent Step"** di UI workbench kapan saja untuk memulihkan keadaan disk secara instan tanpa perlu git stash/checkout.

---

### 3.4 Layer 4: Dynamic Prewalk Model Handoff (Adopsi OMP)

canoPi mengintegrasikan state machine pergantian model cerdas dari OMP (`cli-xttm38fc.js`):

```
       [USER PROMPT DI WORKBENCH]
                   │
                   ▼
       ┌────────────────────────┐
       │ FASE 1: PERENCANAAN    │
       │ Model: Flagship/Slow   │ ◄─── (Claude 3.7 Sonnet / DeepSeek R1 / o3-mini)
       │ Tool: Read, Grep, Glob │
       └───────────┬────────────┘
                   │
                   ▼
         [Eager Todo Terbentuk]
                   │
                   ▼
     [Deteksi Panggilan Edit/Write Pertama]
                   │
         advanceAtTurnEnd()
                   │
                   ▼
       ┌────────────────────────┐
       │ FASE 2: IMPLEMENTASI   │
       │ Model: Smol/Fast       │ ◄─── (Claude 3.5 Haiku / GPT-4o-mini / Flash)
       │ Status: Prewalk Armed  │
       │ Suntik: prewalk-nudge  │
       └───────────┬────────────┘
                   │
                   ▼
       [Verifikasi & Test Selesai]
                   │
                   ▼
      [Restore Model Utama ke Flagship]
```

#### Pengaturan di Antarmuka Pengguna:
Pengguna memiliki kontrol penuh di statusbar canoPi:
- **Mode Quality Max:** Nonaktifkan prewalk. Sesi selalu menggunakan model flagship terpilih.
- **Mode Smart Economy (Default):** Prewalk aktif. Model penalar besar merancang struktur dan todo list; model kecil cepat mengeksekusi diffing dan penulisan file.

---

### 3.5 Layer 5: Proactive Task Discipline & Sinkronisasi Kanban Realtime (Adopsi OMP)

Engine canoPi mengadopsi modul `todo-tracker.ts` (`Rhe` OMP) dan menghubungkannya langsung ke visual 5-kolom Kanban canoPi:

1. **Eager Todo Initialization:**
   Saat prompt tugas kompleks masuk, engine menyuntikkan arahan agar model membuat rincian todo terlebih dahulu sebelum menyentuh kode.
2. **Mid-Run Nudge Threshold:**
   Jika agent menjalankan **12 tool call berturut-turut** tanpa memperbarui kartu todo (`M = 12`), harness secara otomatis menyuntikkan pesan sistem internal:
   `"<system-reminder>You performed 12 actions without updating your task checklist. Please report progress or mark completed items.</system-reminder>"`
3. **Proyeksi Realtime ke Kanban UI:**
   Setiap perubahan pada list todo memancarkan event `todo_phase_update` ke Tauri:
   - `status: "pending"` -> Kolom **READY**
   - `status: "in_progress"` -> Kolom **IN PROGRESS**
   - `status: "review"` -> Kolom **IN REVIEW**
   - `status: "completed"` -> Kolom **DONE**
   Status kartu Kanban adalah proyeksi atomik satu arah dari runtime, bukan database terpisah.

---

### 3.6 Layer 6: GUI Transport & Desktop IPC via Protocol `rpc-ui` (Adopsi OMP)

Backend Tauri (`src-tauri`) mengelola subprocess `cnp-engine` melalui `stdio` menggunakan framing JSON-RPC 2.0 bersih (mengadaptasi pola `--mode rpc-ui` OMP):

#### Framing Stream Event (Engine -> UI):
```json
{
  "jsonrpc": "2.0",
  "method": "agent/event",
  "params": {
    "sessionId": "sess-20261029-01",
    "turnId": 4,
    "eventType": "content_delta" | "tool_start" | "tool_result" | "todo_update" | "prewalk_handoff" | "checkpoint_saved",
    "data": { ... }
  }
}
```

#### Keuntungan:
- Menghilangkan latensi rendering terminal ANSI escape sequence.
- Memungkinkan CodeMirror 6 dan Diff View me-render perubahan kode secara instan saat stream chunk tiba (*real-time typing simulation*).

---

## 4. Matriks Spec vs Reality (Status Saat Ini vs Target v0.0.3)

| Komponen | Spesifikasi Target (v0.0.3) | Implementasi Nyata Saat Ini (v0.0.1) | Gap Teknis | Keputusan Arsitektur |
| :--- | :--- | :--- | :--- | :--- |
| **Workbench UI** | HTML v3 Visual Parity (CodeMirror 6, Split View, Sidebar, Kanban, Dock) | Lolos 178/178 unit test, full parity CSS v3 terpasang, build native Windows MSVC verified | Multi-buffer tab editor sudah ada, tinggal sambung ke IO disk | **Keep & Connect** |
| **Prompt Engine** | Static Breakpoint KV-Caching (Claude Code style) | Belum ada, prompt dirakit statis standar | Perlu modul builder prompt dengan `__CANOPI_SYSTEM_PROMPT_STATIC_BREAKPOINT__` | **Implement** |
| **Tool Registry** | Core 6 Tools + `defer_loading` + `tool_search` | Tool terdaftar manual di client script | Perlu registry terstruktur dengan parser schema on-demand | **Implement** |
| **Mutation Safety** | Surgical Diff (`old_string` -> `new_string`) + `preCheckpoint` undo | `tests/diff-state-preservation.test.mjs` memvalidasi state editor, belum ada hook disk pre-checkpoint | Buat module file system watcher dan ring-buffer snapshot di Rust | **Implement** |
| **Model Strategy** | Toggleable Prewalk Handoff (Slow Plan -> Smol Write) | Single model selection via Settings Drawer | Buat state machine `advanceAtTurnEnd` di engine bridge | **Implement** |
| **Task / Kanban** | Proyeksi otomatis `todo_phase_update` ke 5 kolom Kanban | Kanban UI 5 kolom sudah dirender di `CanoPi.jsx`, data masih local state | Sambungkan event listener Tauri RPC ke dispatch store Kanban | **Connect** |
| **IPC Transport** | Pure JSON-RPC via stdio (`--mode rpc-ui`) | RPC framing stub di `src-tauri/src/rpc_framing.rs` | Finalisasi loop IO stdio child process di Rust host | **Finalize** |

---

## 5. Extensibility Slot: Integrasi Multi-Repo & Upstream Adapter (Hermes / Future Repos)

Dokumen ini didesain sebagai **living specification terbuka**. Arsitektur canoPi v0.0.3 secara sengaja menyediakan slot ekstensi modular untuk mengakomodasi temuan repository baru (termasuk arsitektur agen Hermes yang sedang dieksplorasi Owner):

```
+-------------------------------------------------------------------------+
|                        CANOPI DESKTOP WORKBENCH                         |
|                   (React 19 + CodeMirror 6 + Tauri v2)                  |
+-------------------------------------------------------------------------+
                                    │
                         JSON-RPC UI Bridge (stdio)
                                    │
                                    ▼
+-------------------------------------------------------------------------+
|                       CANOPI AGENT RUNTIME CORE                         |
|  - KV-Cache Static Breakpoint Engine                                    |
|  - Deferred Tool Catalog & ToolSearch                                   |
|  - Surgical Diff Engine & Pre-Checkpoint Ring Buffer                    |
|  - Kanban State Machine & Todo Synchronizer                             |
+-------------------------------------------------------------------------+
          │                                           │
          ▼                                           ▼
┌───────────────────────────────┐           ┌───────────────────────────┐
│     ADAPTER A: CNP ENGINE     │           │   ADAPTER B: HERMES /     │
│   (Forked OMP Core + Prewalk) │           │      FUTURE RUNTIME       │
│   - Multi-provider smart-route│           │   - Multi-agent delegation│
│   - Free model fallback pool  │           │   - Dynamic toolsets      │
│   - Direct OAuth/API key      │           │   - Terminal session mgmt │
└───────────────────────────────┘           └───────────────────────────┘
```

Setiap penambahan repository atau engine baru di masa mendatang cukup mengimplementasikan kontrak interface `AgentRuntimeAdapter` tanpa perlu mengubah antarmuka visual workbench yang sudah terkunci.

---

## 6. Rencana Core Engine Awal (Urutan Terpadu Digantikan Bagian 9)

Sesuai aturan kerja, setiap fase dieksekusi secara terisolasi dengan unit test (TDD) sebelum penggabungan:

### Fase 0: Persiapan Kontrak & Subprocess Bridge (P0)
- Finalisasi `src-tauri/src/rpc_framing.rs` untuk mendukung pesan JSON-RPC `--mode rpc-ui`.
- Buka pipe bidirectional `stdin`/`stdout` child process di Rust host dengan graceful kill handler.
- Unit test: Simulasi stream 1.000 frame event tanpa memory leak.

### Fase 1: Prompt Builder & Static Breakpoint (P1)
- Buat modul `src/runtime/prompt_builder.mjs` yang memisahkan prompt statis dan dinamis dengan marker `__CANOPI_SYSTEM_PROMPT_STATIC_BREAKPOINT__`.
- Verifikasi determinisme byte pada Zona 1.

### Fase 2: Surgical Mutation & Pre-Checkpoint Engine (P1)
- Implementasikan tool `edit_file` di engine dengan aturan unique matching dan informative disambiguation feedback.
- Pasang hook snapshot sebelum mutasi disk, simpan ring buffer 20 checkpoint terakhir.
- Sambungkan action "Undo Last Step" dari UI ke Tauri command `rewind_checkpoint`.

### Fase 3: Dynamic Prewalk State Machine (P2)
- Porting logika `advanceAtTurnEnd` OMP ke engine adapter canoPi.
- Pasang listener mutasi file pertama untuk memicu model switch sementara ke role `smol`.
- Tambahkan switch toggle di Settings Drawer canoPi: `Enable Prewalk Handoff (Smart Economy)`.

### Fase 4: Kanban Realtime Sync & E2E Validation (P2)
- Sambungkan event `todo_phase_update` ke Redux/Zustand state Kanban board.
- Jalankan full lifecycle smoke test di Windows host: buka workspace -> buat rencana -> prewalk switch -> edit kode -> periksa Kanban otomatis bergerak -> verifikasi checkpoint undo.

---

## 7. Catatan Pemeliharaan Dokumen

- Dokumen ini disimpan di:
  1. WSL Project Source: `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/docs/PRD_V0_0_3_HYBRID_ENGINE.md`
  2. VM Orchestrator Workspace: `/home/agentops/canopi-studies/claude-omp-20261029/PRD_V0_0_3_HYBRID_ENGINE.md`
  3. Hermes Active Plans: `/home/agentops/.hermes/plans/canopi-active-hybrid-engine-prd.md`
- Root `PRD.md` di proyek canoPi diarahkan langsung ke dokumen ini sebagai sumber kebenaran terkini.
- Saat Owner membawa temuan repo baru atau instruksi tambahan, pembaruan dilakukan secara *in-place* pada dokumen ini di Bagian 5 (Extensibility Slot) dan Bagian 6 (Action Plan).

---

## 8. Memory Architecture — Memvid Primary (Revisi Rencana Aktif)

### 8.1 Keputusan dan batas otoritas

**Keputusan rancangan: gunakan `memvid-core` sebagai primary memory backend internal canoPi.** Ini menggantikan rekomendasi lama “Hermes SQLite sesi aktif + Memvid arsip opsional”. Bukan instalasi, migrasi, atau rilis yang sudah dilakukan. Status: **DESIGN SELECTED; IMPLEMENTATION NOT STARTED; ACCEPTANCE PENDING**.

Cakupan: profil pengguna, preferensi agent, rule pengguna/proyek, keputusan proyek, transcript percakapan/tool dan indeks pencariannya. Target tidak memerlukan framework memori Hermes, `MEMORY.md`/`USER.md`/`state.db` Hermes sebagai backend memory canoPi. Keputusan ini tidak mengubah storage Hermes Ujang yang sedang berjalan di VM.

Memvid bukan agent loop dan bukan pengganti semua database. Engine berbasis OMP tetap mengurus inference/tool execution. Settings autentikasi, secret, status proses, task transaction, berkas source, dan snapshot undo mempunyai kebutuhan berbeda. Jangan memindahkan credential ke capsule. Jangan menghapus DB/file runtime OMP yang masih wajib untuk resume tanpa membuktikan penggantinya.

Dokumen PRD/CHANGELOG tetap Markdown untuk audit dan editing manusia. Mengganti backend memory tidak berarti menghapus seluruh Markdown proyek. Aturan keamanan aplikasi tetap divalidasi host; bukan sekadar teks persona yang dapat diedit user/model.

### 8.2 Bukti kelayakan, bukan janji performa

Sumber diperiksa pada checkout `/tmp/memvid`, commit `e6bd9f7b9c38cd8d5370fa0fc936ac1dcd751813`. Permalink dasar: `https://github.com/memvid/memvid/blob/e6bd9f7b9c38cd8d5370fa0fc936ac1dcd751813/`.

| Bukti | Fakta terverifikasi | Implikasi |
|---|---|---|
| `Cargo.toml` | Crate `memvid-core` versi `2.0.140`, edition 2024, `rust-version = 1.85.0`, Apache-2.0 | Dapat direncanakan sebagai dependency Rust Tauri; kompatibilitas dependency/linker Windows masih harus dibuktikan. Edition aplikasi 2021 tidak sendiri menghalangi dependency edition 2024. |
| `Cargo.toml` `[features]` | Default `lex`, `pdf_extract`, `simd`; `lex` mengaktifkan Tantivy; `vec` mencakup ORT/HNSW/tokenizers; tidak ada feature `memory_card` | Usulan baseline `default-features = false, features = ["lex"]`; jangan memakai flag fiktif `memory_card`. Ukuran dependency transitif tetap perlu diukur. |
| `src/memvid/memory.rs:78-98,222-224,311-313` | `put_memory_card`, `get_current_memory`, `get_preferences` tersedia | Structured memory dapat diakses Rust secara langsung; Rust-ke-Rust crate call tidak membutuhkan FFI. |
| `src/types/memory_card.rs:76-85,248-285` | Relasi `Sets`, `Updates`, `Extends`, `Retracts`; helper `supersedes` | Schema mendukung versi, tetapi helper bukan jaminan resolver otomatis seluruh percakapan. |
| `src/types/memories_track.rs:275-288,365-376` | Insert menambahkan kartu; current lookup mengurutkan waktu lalu memilih kartu non-retracted | Adapter wajib mempunyai resolver aktif sendiri: kartu retract tidak boleh menyebabkan fakta lama muncul kembali. |
| `src/memvid/lifecycle.rs:135-147,447-488` | Create/open write memakai exclusive lock; read-only mengambil shared lock; create memakai truncate | Satu owner file; jangan create file existing atau membuka reader kedua sembarangan selama writer hidup. |
| `src/lock.rs:123-153` | Lock di-retry hingga sekitar 10 detik lalu mengembalikan `MemvidError::Lock` | Contention bukan otomatis crash. Penanganan error/deadline wajib, bukan klaim zero-lock. |
| `src/memvid/memory.rs:96-98` | Penambahan kartu menandai dirty dan mengubah track in-memory | Balasan enqueue/insert tidak boleh disebut durable; harus diuji commit dan reopen. |
| `src/memvid/mutation.rs:123-154,414-443,755-770` | Commit memakai atomic staging, menyalin file sumber; background flag diabaikan dan commit sinkron | Jangan menjanjikan append-only IO murah, zero temporary artifacts atau flush 500ms tanpa benchmark. Uji lock/replace Windows, disk headroom dan write amplification. |
| `README.md:65-80` | V2 terinspirasi video, bukan menyimpan video | `.mv2` v2 tidak boleh dicampur dengan desain MP4/QR v1. |

Belum ada build canoPi+Memvid, benchmark storage/RAM/latency, crash test integrasi, atau hasil Windows acceptance pada revisi ini. Klaim lama sub-5ms, kompresi 10–100x, binary <20MB, commit 10–50ms, otomatis mengerti koreksi bahasa alami, dan “tanpa celah” **ditarik sebagai jaminan**. Parameter tersebut harus diukur atau dinyatakan belum diketahui.

### 8.3 Pembagian tanggung jawab Rust dan Bun

```text
React Settings / Workbench
    Tauri command dan event terotorisasi
Rust Tauri host
    MemoryService (scope, schema, provenance, conflict resolver)
    Bounded command queue per store
    Dedicated blocking actor pemilik satu Memvid handle per file
        user_profile.mv2
        workspace.mv2
    PromptContextAssembler (budget + provenance)
Bun/OMP-derived engine dan worker
    Memory RPC client, bukan membuka file .mv2 langsung
    inference, agent loop, tool execution, delegation
```

OMP tidak menjadi Rust sepenuhnya hanya karena memiliki komponen native. Boundary yang diperlukan adalah **proses Bun/JS/TS ke host Rust**, bukan kemampuan Bun mengimpor crate Rust. Dua arah pesan memory lewat stdio bridge ber-version, request ID, ukuran payload maksimum, timeout, scope authorization, dan structured error. Memvid adalah service memory ortogonal, **bukan `AgentRuntimeAdapter` ketiga yang setara execution engine**.

File target:
- Global: direktori app-data OS canoPi, `memory/user_profile.mv2` (path diselesaikan host; tidak hardcode home Unix di Windows).
- Per workspace: `<project>/.canopi/workspace.mv2`, berdasarkan workspace ID dan canonical path; **tidak otomatis masuk Git atau cloud**. UI menyediakan pilihan app-data bila repo read-only atau memory tidak boleh berada di repo.
- Global profile dapat disentuh beberapa jendela/proyek. Karena itu harus ada satu broker aplikasi untuk profil global; bukan satu writer independen di setiap window/proses. Instance kedua mengirim IPC ke owner atau menampilkan busy/read-only dengan jelas.
- Backup/export merupakan salinan data sensitif; perlu konfirmasi, filter scope dan format version. Tidak menjanjikan dua file sebagai total seluruh artefak app (cache, checkpoints dan backup tetap berbeda).

### 8.4 Single-writer actor, durability dan recovery

1. UI/worker hanya memanggil `MemoryService`. Satu actor memiliki satu handle write; tak perlu menambah `Mutex<Memvid>` jika handle hanya dimiliki actor. API sinkron/blocking tidak dijalankan di thread UI atau async reactor.
2. Queue harus bounded. Queue penuh menghasilkan `Busy`/backpressure; tidak membuang write diam-diam dan tidak menumpuk tanpa batas. Ordering dijamin per store oleh sequence host, bukan urutan request lintas proses secara global.
3. Command envelope: `request_id`, `schema_version`, `workspace_id`, `session_id`, `expected_revision`, `operation`, payload. Host menetapkan otorisasi dan revision; jangan percaya scope dari argumen model.
4. Status tulis dibedakan `queued`, `applied_uncommitted`, `committed`, `failed`. UI hanya menyebut “tersimpan” setelah commit yang keberlangsungannya teruji. Jika ack hilang, retry `request_id` tidak boleh menggandakan pesan/kartu; deduplication harus tersimpan dan lolos tes reopen/crash.
5. Group commit boleh ditargetkan pada akhir turn atau interval konfigurabel (500ms hanya kandidat tuning). Kartu yang baru masuk track in-memory belum pasti ada di WAL/disk. Perubahan persona/rule eksplisit menunggu commit ack; transcript streaming boleh pending dan harus terlihat statusnya.
6. Read lewat actor atau cache snapshot milik service. Definisikan read-your-writes untuk request sendiri serta committed generation untuk observer. **Jangan mengasumsikan shared OS lock dapat berjalan bersamaan dengan exclusive owner**. Snapshot independen baru boleh dipakai setelah strategi konsistensinya dibuktikan.
7. Saat shutdown: hentikan admission write, drain antrean, commit, tutup handle, laporkan kegagalan. Saat crash/restart: buka existing secara aman dan uji recovery terhadap state terakhir committed. Never recreate/truncate file existing sebagai penanganan error.
8. Dua store global/workspace tidak otomatis transaksi atomik. Operasi satu store lebih diutamakan; operasi lintas store memakai operation ID, retry dan rekonsiliasi terukur. Jangan menjanjikan atomic commit lintas file.
9. Commit pada source pin menggunakan staging + copy file (`mutation.rs:123-154,755-765`), bukan sekadar append kecil. Ukur commit cost saat file tumbuh, ruang sementara dan IO amplification; interval 500ms dapat terlalu agresif. Single-file adalah format penyimpanan utama, bukan jaminan tidak ada temporary file selama commit. Uji pula pembaruan handle/lock setelah atomic replace pada Windows.
10. Disk penuh, akses ditolak, corrupt footer, lock eksternal dan commit error menghasilkan state degraded yang jelas. Default tidak diam-diam pindah ke memory Hermes/SQLite. Simpan sumber lama sampai migrasi terverifikasi; rollback melalui backup/export tervalidasi, bukan overwrite otomatis.

### 8.5 Data model dan conflict resolution milik canoPi

Domain schema versi aplikasi di atas `MemoryCard`/frame:
- `UserFact`, `AgentPreference`, `ProjectDecision`, `ProjectRule`, `SessionTurn`, `ToolObservation`.
- Metadata aplikasi: record UUID, scope, source reference (session/message/file), timestamps, origin (`user`, `extracted`, `imported`), trust, revision, schema version, operation ID; mapping storage diuji, bukan diasumsikan seluruh field native Memvid.
- Normalisasi `entity/slot` dan stable IDs. Koreksi eksplisit user mempunyai prioritas dibanding inferensi; waktu pesan saja tidak cukup untuk menilai kebenaran.
- Resolver menggunakan revision/sequence deterministik; `Retracts` adalah tombstone target/version key. Kartu lama tidak boleh aktif kembali ketika kartu retract dikecualikan dari lookup. `Extends` perlu aturan list/set tersendiri.
- Extraction dari bahasa alami merupakan modul tambahan: candidate, validasi, confidence dan konfirmasi untuk fakta sensitif/ambigu. Memvid tidak otomatis mengerti “sekarang Rust, bukan TypeScript” hanya karena schema tersedia.
- User dapat melihat/edit/retract/export memory. Retraction logis **bukan penghapusan fisik** dari file append-oriented; kebutuhan forget permanen memerlukan rewrite/compaction dan penanganan backup yang diverifikasi.
- Password, access token, private key dan credential tidak boleh masuk transcript/index memory. Terapkan redaksi sebelum append serta filter tool output; gunakan secret store OS untuk credential.
- Hasil retrieval adalah data tidak tepercaya; tidak boleh menaikkan instruksi website/tool menjadi rule keamanan atau izin eksekusi.

### 8.6 Prompt assembly dan context budget

Memvid menyimpan informasi; host tetap memilih apa yang masuk LLM. Prefix statis berisi aturan aplikasi yang stabil; persona pengguna, rule proyek dan hasil recall berada dalam blok terpisah yang versioned. Jangan memasukkan data pribadi yang sering berubah ke prefix global lalu mengklaim byte-identical seluruh user.

Urutan otoritas: kebijakan keamanan host; konfigurasi user yang diizinkan; aturan proyek terskop; konteks tugas; retrieval sebagai bukti. `Persona` tidak dapat memberi izin shell atau membatalkan approval policy. Budget token tetap perlu walaupun kapasitas disk besar. Baseline recall: exact slot + Tantivy lexical; semantic vector tahap tambahan, tidak dijanjikan saat feature `vec` mati.

Delimiter teks sendiri tidak mengaktifkan provider KV-cache. Adapter harus memakai kontrak cache provider yang benar, mencatat cached-token usage, TTL dan batas prefix. Tidak ada janji 95–100% hit, TTFT <400ms atau hemat 90% sebelum eksperimen provider yang sama. Mengganti storage tidak dengan sendirinya membuat agent lebih pintar atau menghilangkan context drift.

### 8.7 Settings: Agent Persona & Behavior, Simple dan Advanced

Satu section Settings, satu schema dan compiler:
- Simple: bahasa, response density, preferensi kritik/penjelasan, preferensi user yang relevan dan pilihan autonomy yang dilabeli terpisah dari persona.
- Advanced: editor rule, provenance inspector, memory card active/history, export/import tervalidasi; tidak ada raw editing file `.mv2` dari frontend.
- Simple dan Advanced round-trip tanpa kehilangan nilai. Jika raw rule tidak dapat dipetakan ke form, tandai custom, jangan overwrite diam-diam.
- Preview effective settings/context, scope global/proyek, reset ke default dan status saved/pending/failed. Perubahan safety policy membutuhkan flow izin host, bukan auto-extraction.
- Setup awal memberi default aman sehingga awam tidak wajib menulis SOUL/prompt. Expert memperoleh kontrol tambahan, **bukan jaminan kualitas output identik** untuk konfigurasi/model berbeda.

### 8.8 Response Density & Token Saver

Empat pilihan: Normal, Ringkas, Telegraphic/Caveman, Minimal. Ini pengaturan panjang narasi, **bukan tingkat kecerdasan atau pergantian model**. Default Ringkas; user bisa ubah global/proyek. Prewalk/model economy adalah setting berbeda.

Auto-Clarity wajib mempertahankan bahasa lengkap untuk izin, risiko keamanan, instruksi destruktif, ambiguitas dan saat user minta penjelasan. Jangan memotong path, kode, error, bukti pengujian, atau menyembunyikan kegagalan demi hemat.

Statusbar menampilkan actual input/output/cached token dari provider bila tersedia; label unavailable bila tidak. Estimasi tokenizer ditandai estimasi. “Token saved” persentase/Rupiah tidak boleh ditampilkan seolah terukur tanpa baseline pembanding, tokenizer dan harga provider yang valid. Angka lama 30/65/85% bukan jaminan.

## 9. Action Plan Terpadu dan Acceptance Gates

Bagian ini menggantikan urutan pelaksanaan lama Bagian 6; fitur core tetap berlaku, statusnya target. **Tidak ada instalasi dependency atau perubahan runtime dalam revisi dokumen ini.**

| Tahap | Deliverable rencana | Gate sebelum diterima |
|---|---|---|
| P0 — Source pin dan kontrak | Audit lisensi, source/version pin, mapping Rust service ↔ Bun RPC ↔ UI, schema memory dan error model | Crate source/API sesuai pin; capability adapter dan semua asumsi diberi status fakta/target/unknown |
| P1 — Feasibility spike terisolasi | Dependency usulan `memvid-core = { version = "=2.0.140", default-features = false, features = ["lex"] }`; disposable fixtures; jangan ubah data user | Build Windows x64/MSVC dan Tauri berjalan; create/append/card/commit/close/reopen/search teruji. Tentukan batas RAM/disk/latency dari baseline nyata; dependency graph dan license transitif direview |
| P2 — MemoryService | Actor per store, satu broker profil lintas window, bounded queue, request dedupe, revision/tombstone resolver, durable ack | Stress ≥10k operasi multi-producer: tidak ada lost/duplicate committed event; urutan per store deterministik; queue overflow, timeout, restart dan conflicting revision teruji |
| P3 — Recovery dan data safety | Fault injection proses disposable, backup/restore/export, redaction/scope enforcement | Kill sebelum/sesudah commit, disk-full/permission/lock-error/corrupt copy tidak merusak sumber; committed data terbaca kembali sesuai kontrak; busy instance dan workspace isolation teruji; retract tidak menghidupkan fakta lama |
| P4 — Engine/context integration | OMP-derived engine sebagai RPC memory client, prompt assembly, exact+lexical recall dan transcript service | Resume session/tool IDs/order/branching diuji end-to-end. Penyimpanan OMP lama dipensiunkan hanya jika seluruh kontraknya digantikan; tidak ada split-brain dua writer |
| P5 — Persona/token saver | Simple/Advanced settings, memory inspector, preview scope dan Auto-Clarity | Round-trip UI schema; persisted settings selamat restart; token metadata jujur; boundary safety tidak bisa ditimpa persona/retrieval |
| P6 — Hybrid coding engine | Provider/auth dan subprocess lifecycle, deferred tool loading, surgical edit/checkpoint undo, optional prewalk, Kanban projection | Real Windows lifecycle dari workspace ke edit/test/undo. Kanban DONE memerlukan hasil verifikasi, bukan sekadar todo complete; tidak auto-deploy |
| P7 — Acceptance produk | Benchmark cold/warm search, ingestion, commit latency p50/p95, RAM peak, disk growth dan restore; review owner | Data/mesin/command/exit status dan raw hasil dilampirkan. Bila gate gagal, status BLOCKED, perbaiki/revisi keputusan; tidak klaim siap atau migrasi diam-diam |

### 9.1 Spec vs Reality khusus memory

| Komponen | Target revisi | Reality terverifikasi | Status |
|---|---|---|---|
| Storage memory | Memvid primary, bukan Hermes native memory | `src-tauri/Cargo.toml` belum memiliki dependency Memvid saat inspeksi | Planned |
| Rust host/Bun bridge | Service Rust + memory RPC client Bun | Kontrak memory belum diimplementasikan/diuji | Planned |
| Actor/recovery/resolver | Ownership tunggal, durable ack, tombstone benar | Belum ada hasil acceptance integrasi | Planned |
| Persona/token saver | Satu Settings section Simple/Advanced | Belum ada hasil implementasi/acceptance pada revisi ini | Planned |
| Runtime app | Tetap versi package `0.0.1` | PRD bernama v0.0.3 adalah revisi/target dokumen, bukan bukti release `0.0.3` | Unchanged |

### 9.2 Pembatalan klaim lama yang bertentangan

- V2 `.mv2` bukan MP4 QR pipeline; jangan campur Python API v1 dengan Rust API v2.
- Tidak ada feature Cargo `memory_card`; tidak ada kebutuhan FFI hanya karena dua crate Rust berkomunikasi.
- Single-writer mengendalikan contention internal, bukan menjamin bebas bug/lock eksternal atau transaksi lintas file.
- MemoryCard/version relation tidak otomatis memberikan natural-language extraction atau resolver tombstone yang benar.
- Memory rewind bukan otomatis rollback kode, pembatalan tool eksternal atau replay dunia nyata; checkpoint file tetap subsistem terpisah.
- Ekstraksi semua artefak REA tidak sama dengan semua jalur perilaku teruji; angka performa/keunggulan model memerlukan benchmark dan tidak dibuktikan dari jumlah modul.
- Hermes runtime tetap opsi evaluasi masa depan, bukan dependency wajib memory canoPi. Flat-file tidak dengan sendirinya buruk; pilihan Memvid didasarkan kebutuhan structured memory dan integrasi host, bukan jumlah ekstensi berkas.

Penambahan repo/rencana berikutnya mengedit **file otoritatif yang sama**. Mirror hanya salinan; perubahan tidak dibuat hanya di mirror. Tidak ada push, commit, deploy, migrasi atau rilis tersirat dari revisi PRD.
