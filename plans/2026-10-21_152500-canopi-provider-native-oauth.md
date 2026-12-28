# canoPi Providers — Native OAuth Login (PRD v1.0)

> Status: APPROVED-BY-OWNER (instruksi: "implement sampe jadi dan selesai, delegate + model worker")
> Sumber: audit upstream OMP (`deleg_a21b93e0`, diverifikasi parent) + audit app-layer (`deleg_e72866c9`) + spot-check SSH parent.

**Goal:** Halaman Providers canoPi bisa login provider tanpa paste API key (OAuth: Antigravity, OpenAI Codex, Gemini CLI, dll) lewat tombol Connect, menampilkan status koneksi, jalur manual API key untuk provider eksternal tetap ada dan tidak berubah.

---

## 1. Fakta Terverifikasi (FAKTA, bukti source)

### 1.1 Upstream OMP (bundel `_upstream/oh-my-pi/`)
- Registry OAuth: `packages/ai/src/registry/oauth/index.ts:160-168` `getOAuthProviders()`, dari `packages/catalog/src/compat/rules/auth/*.kdl` (94 file).
- Provider OAuth-code (tanpa key): `anthropic`, `openai-codex`, `google-antigravity`, `google-gemini-cli`, `openrouter`, `devin`, `gitlab-duo(+agent)`, `stencil`, `zai-coding-plan`. Device-code: `factory-droid`, `kimi-code`, `muse-code`, `xai-oauth`.
- Free tier: FAKTA `packages/ai/README.md:1029` Gemini CLI free tier. DUGAAN: Antigravity free. "OpenCode Free" TIDAK ada di source (ada `opencode-zen/go` = api-key).
- NVIDIA: FAKTA `rules/auth/nvidia.kdl:3-9` = `login "api-key"` (buka NGC, paste `nvapi-...`, validasi opsional). Bukan OAuth.
- Wire contract (terverifikasi parent):
  - Transport: JSONL stdio, `omp --mode rpc` (`docs/rpc.md:1-9`).
  - `wire/commands.ts:300-313`: `get_login_providers` → `{providers:[{id,name,available,authenticated}]}`; `login {providerId}` timeout 600s. **Tidak ada `logout`.**
  - Alur login (`rpc-mode.ts:2324-2377`): `open_url` (fire-and-forget) → `input` non-secret (host balas `extension_ui_response {id,value}`) → `refreshProvider(providerId,"online")` otomatis → response sukses. Prompt `secret` ditolak.
  - Status: `authenticated = authStorage.keys.source(id) !== undefined` (`rpc-mode.ts:2317`).
  - Auth storage: SQLite `~/.omp/agent/agent.db` (`packages/ai/src/auth/types.ts:380`) — canoPi pakai `PI_CODING_AGENT_DIR=<profile_dir>` jadi DB di profile dir app.
  - Loopback callback per provider (`docs/auth-broker-gateway.md:62`): anthropic:54545, openai-codex:1455, google-gemini-cli:8085, google-antigravity:51121.

### 1.2 App canoPi (audit `deleg_e72866c9`, branch dev @ `20f7495`)
- Engine: `cnp-engine --mode rpc-ui` di-spawn Rust (`main.rs:228-235`), NDJSON, handshake `ready`→`negotiate_protocol` v2→`open_session`, frame di-emit ke webview (`main.rs:353-355`).
- **G1 (inti)**: allowlist `allowed_command` (`main.rs:75-84`) TIDAK memuat `login`/`get_login_providers` → `rpc_send` tolak "RPC command not allowlisted".
- **G2**: `invoke_handler` (`main.rs:809`) tanpa command login/oauth; wrapper JS `runtime/omp.js` + `runtime/native.js` tanpa fungsi login.
- **G3**: `open_url` hanya salin-clipboard + toast (`CanoPi.jsx:1200-1206`, `2381`); tidak ada plugin opener (`Cargo.toml:12-13`, `capabilities/default.json:6`).
- **G4**: `provider_status` = `hasKey` saja (`main.rs:2162`); chip "Key saved/No key" (`CanoPi.jsx:2292`); tanpa konsep koneksi akun.
- **G5**: persistensi app hanya `models.yml` (apiKey wajib); token OAuth di agent.db engine (di luar import, `main.rs:1418`).
- **G6**: `BUILTIN_PROVIDERS` (`main.rs:1428-1438`) tanpa id `google-antigravity`/`openai-codex`.
- **G7**: frame `input` non-one-way → router `CanoPi.jsx:1239-1243` → `NativeDialog` generik (bisa dipakai untuk paste redirect; tanpa konteks login).
- **G8**: simpan provider → `restartRequired:true`; refresh status hanya mount/interval/simpan (`CanoPi.jsx:800,1168,791`).
- **G9**: `ProviderImport.jsx` komponen mati (tak di-import) — UI OAuth jangan di sana.
- **G10**: engine env di-scrub + `CANOPI_STRICT_ENDPOINTS=1` (`main.rs:593-608`); interaksi strict-endpoint vs callback loopback OAuth belum terverifikasi.
- Frame one-way (`main.rs:529`): `notify|setStatus|setWidget|setTitle|set_editor_text|open_url` — tidak didaftarkan ke `ui_requests`, tidak bisa di-reply.

## 2. Scope Implementasi

**Prinsip: perubahan additive minimal, desain halaman Providers yang ada tidak dirombak.**

- **T1 — Rust (allowlist + reply path)**:
  - Tambah `get_login_providers` dan `login` ke `allowed_command` (`main.rs:75-84`).
  - Pastikan frame `input` dari `login` terdaftar agar `rpc_ui_reply` (`main.rs:724-739`) bisa membalas `extension_ui_response` (cek apakah non-one-way frame otomatis terdaftar; kalau tidak, daftarkan).
  - Tambah helper buka URL eksternal aman (hanya `http/https`) dengan fallback platform (Windows `cmd /C start`, macOS `open`, Linux `xdg-open`) — ATAU pakai jalur yang sudah ada bila terbukti cocok; keputusan diimplementer dengan bukti.
  - Review G10: cari kode `CANOPI_STRICT_ENDPOINTS` di repo; pastikan token-exchange https + callback loopback tidak diblokir; kalau ada risiko, catat sebagai temuan + mitigation.
- **T2 — Frontend (Connect flow)**:
  - Ambil daftar provider status via `get_login_providers`; render section OAuth di `ProviderSetupSection` (bukan `ProviderImport.jsx`): nama + badge `authenticated` (Connected/No connections) + tombol **Connect**.
  - Connect → `sendRpc login {providerId}` → event `open_url` → buka browser sistem (fallback: toast + clipboard seperti sekarang) → frame `input` tampil via `NativeDialog` (paste redirect URL) → sukses → refresh status + `get_available_models` (refresh katalog otomatis dari sisi OMP).
  - Handle error login → toast pesan error engine.
  - Jalur NVIDIA/`api-key`-with-auth-url memakai alur `open_url`+`input` yang sama bila sinkron dengan desain; kalau tidak, biarkan di jalur Save Key sekarang (keputusan implementer, catat).
- **T3 — Status**: gabung `get_login_providers.authenticated` dengan `provider_status` di UI sehingga provider OAuth tampil "Connected" tanpa apiKey.
- **T4 — Test & validasi**:
  - Test kontrak baru (mock frame login: open_url → input → sukses) di `tests/` gaya `provider-onboarding.test.mjs`.
  - Jalankan: `node --test tests/provider-onboarding.test.mjs tests/syntax.test.mjs` (+ test baru), suite JS tanpa `markdown-gfm`, `git diff --check`.
  - `cargo check`/`cargo test` di `src-tauri` bila toolchain ada; kalau tidak, laporkan blocker jangan klaim lolos.
  - **DILARANG commit/push** — perubahan dibiarkan di working tree untuk review parent.

## 3. Batas Verifikasi (jujur)
- Live login OAuth butuh akun Owner (Google/ChatGPT) → tidak diverifikasi worker; ditandai.
- Build penuh terhambat `@rollup/rollup-linux-x64-gnu` hilang (pre-existing) → validasi terbatas ke test JS + cargo check.
- "OpenCode Free" tidak ada di source OMP — kalau memang ada di dashboard lain, perlu klarifikasi sumber.
- NVIDIA tetap butuh `nvapi-` key (source `nvidia.kdl`) — "tanpa key" tidak didukung upstream saat ini.

## 4. Risiko
- ~~G10 strict-endpoint vs loopback callback~~ → **TERSELESAIKAN saat investigasi**: `transport-fetch.ts:151` `if (loopback(host)) return` → callback loopback aman; OAuth code path tidak memakai `transportFetch`. Catatan tanpa ubah kode.
- Tidak ada `logout` via wire → v1 tanpa tombol logout.
- **Timeout `request()` `main.rs:433-438` default 15s** → `"login" => 600` wajib (tanpa ini login dibunuh sebelum 600s wire timeout).
- **Buka URL Windows**: `cmd /C start` DITOLAK (URL OAuth ber-& di-split cmd.exe → risiko injeksi argumen). Keputusan: `rundll32.exe url.dll,FileProtocolHandler <url>` (tanpa shell), macOS `open`, Linux `xdg-open`, std `Command` saja.
- **Toolchain Rust tidak ada di WSL** (cargo/rustc/rustup kosong, verified find) → unit test Rust ditulis tapi tidak bisa dijalankan lokal; validasi Rust final = CI Windows (`windows-build.yml`).
