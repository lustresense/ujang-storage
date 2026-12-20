# canoPi Desktop — Product Requirements & Execution Plan

**Versi:** 4.2 (status diperbarui setelah review writer provider)  
**Status:** writer native OMP `models[]` dan test kontrak diperbarui; validasi JS 78/78 lolos tanpa `tests/markdown-gfm.test.mjs`; build tetap terblokir dependency native Linux yang tidak ada di `node_modules`  
**Tanggal:** 20 Oktober 2026 (updated setelah verifikasi 78/78 test)

## 1. Visi

**canoPi adalah desktop AI-agent workspace yang menggabungkan chat, pemilihan provider/model, routing, OMP sebagai agent engine, serta Kanban dan observability dalam satu pengalaman yang koheren.** Tujuannya memberi pengguna kebebasan memilih layanan/model, bukan memaksa UI vendor tertentu.

"Satu tempat" berarti satu aplikasi dan satu konfigurasi/workflow untuk pengguna. Itu **belum berarti** semua komponen harus satu OS process: implementasi OMP sekarang diluncurkan sebagai child process melalui Rust/Tauri. Router akan diputuskan melalui spike arsitektur, dengan target tidak meminta pengguna memasang atau mengelola 9Router terpisah. Tidak ada asumsi semua provider mendukung OAuth.

## 2. Masalah Pengguna & Hasil

- Pengguna ingin memilih provider dan model dari canoPi, lalu menjalankan agent OMP tanpa berpindah-pindah GUI.
- Pengguna ingin paham request dikirim melalui jalur mana, model aktif, kegagalan/limit, dan aktivitas agent.
- Chat harus jadi layar utama: percakapan berada di tengah, pesan user lebih terang dari jawaban agent, komposer dan model selector mudah dijangkau.
- Kanban dan telemetry membantu saat dibutuhkan, tetapi tidak mendominasi chat.
- Aplikasi harus ringan. Klaim keunggulan RAM wajib dibuktikan dengan benchmark komparatif dan workload yang sama, bukan angka asumsi.

## 3. Prinsip Produk yang Dikunci

1. **Preservasi UI:** visual canoPi yang ada sudah disukai Owner. Jangan ganti branding, palet, glassmorphism, logo, atau layout global tanpa kebutuhan eksplisit. Perubahan pertama sempit: center-kan area baca chat dan perjelas bubble user.
2. **Chat-first, dashboard on-demand:** halaman pembuka tetap composer/chat. Dashboard menjadi area terpisah yang dapat dicapai jelas dari navigasi.
3. **Provider-agnostic:** provider yang didukung OMP tersedia melalui konfigurasi canoPi. OAuth hanya untuk provider dengan flow publik/resmi yang boleh dipakai aplikasi pihak ketiga; selain itu sediakan API key atau kompatibilitas endpoint, sesuai dukungan OMP.
4. **Tidak menjanjikan universal OAuth:** tidak mengakali login resmi, menyamar sebagai aplikasi vendor, atau menyimpan token di localStorage. Dukungan OAuth/provider harus divalidasi satu per satu, termasuk Terms of Service.
5. **OMP tetap execution engine:** gunakan protocol RPC dan model/provider capability yang benar-benar dilaporkan runtime. UI tidak boleh memalsukan provider, limit, usage, atau status agent.
6. **Router bukan asumsi implementasi:** tujuan UX ialah provider routing terpadu; embedded Rust proxy hanya dipilih bila spike menunjukkan perlu dan feasible. Jangan fork/bundle 9Router atau menulis router kedua sebelum membandingkan OMP's built-in provider routing, endpoint/model config, dan router eksternal yang ingin disatukan.
7. **Resource claims terukur:** target performa ditetapkan setelah baseline cold start/idle/streaming dan metode pengukuran disepakati. Tidak ada angka RAM kompetitor yang diklaim sebagai fakta tanpa pengukuran sumber yang dapat diulang.
8. **No destructive repo cleanup:** repo WSL saat ini dirty; perubahan hanya pada area yang jelas diminta. Tidak reset, stash, commit, push, atau menghapus perubahan existing.

## 4. Audit Baseline Source (fakta saat revisi)

Repo kerja: `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e/` di WSL, branch `dev`, remote `origin` menunjuk path lokal Windows `D:/dadang/Codes/...`, bukan remote push GitHub.

- Audit git menunjukkan **80 tracked files modified** dan `git diff --stat` sekitar 24,975 insertions / 24,909 deletions; banyak perubahan berupa line-ending/formatting. Perubahan ini bukan baseline bersih dan harus dipreservasi.
- `src/app/CanoPi.jsx` sekarang LF; working diff semantik pada file ini terbatas pada CSS transcript/user bubble dan selector model di Composer. Repository tetap memiliki banyak file dirty dari pekerjaan sebelumnya; jangan menormalisasi atau membersihkan diff lama.
- Stack source: Tauri v2, Rust, React 19, Vite. `src-tauri/src/main.rs` berisi Tauri commands, process supervisor, RPC, serta provider config; `rpc_framing.rs`, `provider_endpoint.rs`, `native/` adalah modul terpisah. Belum terlihat modul router HTTP terdedikasi.
- `Cargo.toml` punya Tokio dengan `net`, `process`, `io-util`, `sync`, `time`, `rt-multi-thread`, `macros`; belum ada dependency HTTP router/client khusus yang tampak di manifest.
- OMP dibuka sebagai child process dari Rust/Tauri, lewat stdio JSONL RPC. Commands mencakup `get_available_models`, `set_model`, `get_state`, `get_subagents`.
- Provider saat ini disimpan dalam profil canoPi melalui `provider_save_key`; UI menyebut API-key-first. Ada custom endpoint dan provider-definition import yang sengaja tidak mengimpor auth database OMP atau secret.
- Endpoint security sudah ketat: HTTPS untuk endpoint publik, HTTP hanya untuk loopback terverifikasi, URL userinfo ditolak, private/link-local/metadata diblokir kecuali kebijakan eksplisit yang aman.
- UI `CanoPi.jsx` memuat `Topbar`, `Rail`, `Home`, `Conversation`, `Transcript`, `Composer`, `Board`, dan Settings drawer. Task board merupakan view session, bukan dashboard router. Dashboard MVP ditambahkan belakangan di task ini; cek diff terbaru untuk acceptance.
- `Transcript` merender role `user` dan `asst` sebagai class berbeda; inline CSS berada dalam `src/app/CanoPi.jsx`. Home/composer dan percakapan punya layout tersendiri. Area perubahan visual bisa dibatasi ke style `.transcript`, `.msg.user`, `.msg.asst`, `.home-in`, `.composer` dan aturan responsif terkait.
- Verifikasi terbaru (20 Okt 2026): `node --test tests/provider-onboarding.test.mjs tests/syntax.test.mjs`: **16/16 pass**; seluruh `tests/*.test.mjs` kecuali `tests/markdown-gfm.test.mjs`: **78/78 pass**. `git diff --ignore-space-at-eol --check -- src-tauri/src/main.rs tests/provider-onboarding.test.mjs`: bersih. Test markdown tetap dikecualikan karena esbuild binary WSL/Linux tidak tersedia pada dependency tree ini.
- Build aktual via Node 20.20.2 (`node node_modules/vite/bin/vite.js build`) gagal dengan exit 1: modul optional native `@rollup/rollup-linux-x64-gnu` tidak ditemukan. Tidak ada dependency yang dipasang/diubah. `cargo` tidak tersedia di WSL PATH; Rust tests belum terverifikasi.
- Provider writer kini menyimpan model override sebagai OMP `models[]` entries (`id`, `name`, optional `api`), lalu memanggil `update_yaml_providers`; test kontrak provider lulus. Belum ada request live ke provider, validasi konfigurasi dari OMP runtime, atau UI/runtime acceptance.
- `src/app/CanoPi.jsx` semantik diff saat ini: 10 insertions / 4 deletions. `git diff --ignore-space-at-eol --check -- src/app/CanoPi.jsx` bersih. Whole repo tetap punya perubahan lama, beberapa CRLF diff lama menghasilkan whitespace warning di file lain.

### Hal yang belum terbukti

- Benchmark RAM canoPi versus Antigravity/ChatGPT dengan versi, OS, workload, durasi, dan metrik setara.
- OAuth 1-klik publik untuk Antigravity, ChatGPT/OpenAI, Anthropic, atau layanan lain di aplikasi pihak ketiga.
- OMP mendukung hot-switch endpoint/provider di tengah sesi tanpa RPC tambahan/restart. Model-switch RPC `set_model` sudah terbukti di source/UI; endpoint-switch belum dibuktikan.
- **Routing source audit (async worker, diverifikasi terhadap lokasi upstream yang dilaporkan):** OMP punya provider/model routing native melalui `models.yml` dan custom `baseUrl`; precedence tercatat per-model `baseUrl` > provider config > default (`_upstream/oh-my-pi/packages/coding-agent/src/lib/xai-http.ts`). RPC `get_available_models` dan `set_model` tersedia (`.../modes/rpc/rpc-types.ts`, `rpc-mode.ts`). Client transport memakai wrapper proxy (`.../live/transport.ts`), tetapi bukti `HTTP_PROXY`/`HTTPS_PROXY` yang ditemukan hanya untuk Claude trace forwarder, bukan bukti semua request model mengikuti env proxy. **Kesimpulan:** embedded router belum terbukti perlu; native routing adalah opsi pertama. Dashboard live request telemetry tetap belum terbukti. `PI_REQ_DEBUG=1` disebut menghasilkan dump request/response lokal, tetapi format, cakupan, redaksi, dan keamanan dump belum diverifikasi dan tidak boleh langsung dipakai sebagai telemetry produk.
- Kanban global lintas project/session belum ada; board hanya view read-only task OMP untuk session aktif. Dashboard menunjukkan config provider, model/session, dan status engine nyata, tetapi request telemetry belum tersedia dan dilabeli unavailable.

## 5. UX Requirements

### 5.1 Chat utama

- Default launch mengarah ke Home/chat dan input prompt jelas.
- Chat transcript memakai lebar baca terpusat dan responsif; jangan mengubah keseluruhan workspace menjadi tampilan baru.
- Bubble user punya surface lebih terang/elevated dari assistant response, tetap kontras pada tema gelap dan terang. Assistant response tetap tanpa bubble berat bila konsisten dengan UI saat ini.
- Bottom composer menampilkan model aktif/pemilih model secara mudah dijangkau. Pilihan model hanya dari daftar yang dilaporkan engine atau konfigurasi valid.
- Ketika model/provider gagal atau rate-limited, tampilkan status yang benar bila sumber data runtime tersedia. Jika engine tidak memberikan informasi limit, jangan menampilkan angka/status seolah fakta; tampilkan error dari provider secara jujur dan tawarkan pindah model.

### 5.2 Navigasi Dashboard

Dashboard harus punya pintu masuk yang jelas tanpa menggeser chat sebagai tampilan awal. Isi target tahap lanjut:

- **Providers & Models:** koneksi/config, model yang tersedia, provider aktif, test koneksi; OAuth hanya setelah dukungan resmi terverifikasi, API-key/custom endpoint sebagai alternatif.
- **Requests / Routing:** log bounded dan redacted: waktu, provider/model alias, status, latency, error category. Jangan simpan body prompt, authorization headers, API keys, raw token, atau content sensitif secara default. Telemetry hanya jika ada sumber request aktual.
- **Kanban:** pekerjaan/todo yang berasal dari state nyata OMP (`get_state` dan subagent events). Board yang tampil harus menyatakan scope session/project; jangan sebut global jika data lintas sesi tidak ada.

### 5.3 Model selection

- Selector memungkinkan mengganti model sesuai kemampuan engine/runtime.
- Terapkan selection hanya setelah RPC `set_model` berhasil; kegagalan mempertahankan model sebelumnya dan menampilkan error.
- Tidak ada auto-fallback diam-diam. User memilih model pengganti atau secara eksplisit mengaktifkan kebijakan fallback nanti.

## 6. Arsitektur & Keputusan yang Masih Terbuka

### 6.1 Provider routing

Sebelum menambahkan proxy, audit jalur request upstream OMP dan bandingkan tiga opsi:

A. **OMP native config/model routing** — preferensi bila memenuhi kebutuhan provider, switching, dan observability.  
B. **Router compatibility/service yang sudah ada, dikelola dari canoPi** — opsi bila stabilitas dan kompatibilitas lebih baik; tidak boleh meminta instalasi manual sebagai prasyarat user baru bila bisa dibundel/dibroker secara aman.  
C. **Embedded Rust HTTP proxy** — hanya bila A/B tidak memenuhi acceptance. Butuh threat model SSRF/DNS rebinding, auth isolation, streaming pass-through, cancellation, TLS, backpressure, bounded logs, proxy lifecycle, port/IPC policy, dan contract tests.

**Spike wajib** membuktikan routing path dengan fake/local upstream yang dikontrol, tanpa mengirim credential atau prompt ke provider produksi. Catat dependency, binary/process footprint, latency, stream correctness, failure behavior, secret boundary, serta apakah semua OMP traffic lewat jalur tersebut.

### 6.2 OAuth dan credentials

- OAuth provider-spesifik, dengan PKCE/state/redirect validation, scope minimum, token refresh/revoke, OS credential store, dan security review.
- Implementasi hanya setelah docs resmi membolehkan third-party client dan callback/redirect design feasible. OAuth internal/undocumented/reverse-engineered bukan MVP.
- API key tetap opsi bagi provider yang tidak menyediakan OAuth publik. Simpan melalui mekanisme OS secret store bila integrasi tersedia; jangan simpan di workspace/localStorage.

### 6.3 Frontend stack

Tetap React 19 + Vite untuk scope ini. Belum ada bukti Astro menurunkan RAM WebView2; migrasi menambah risiko dan tidak memenuhi kebutuhan desain/fitur secara langsung. Optimasi frontend diukur lewat profiling DOM, transcript length, event update, dan resource usage sebelum menambah virtual scrolling.

## 7. Roadmap Berurutan dan Acceptance

### Phase 0 — Baseline & repo safety (sedang berlangsung)

- Verifikasi repo, perubahan dirty, toolchain/test baseline; jangan mengubah pekerjaan sebelumnya.
- Dokumentasikan known test blocker WSL esbuild binary.
- Tetapkan benchmark RAM sebelum mengklaim kemenangan resource.

**Gate:** baseline tercatat dan area diff aman diketahui.

### Phase 1 — UX chat refinement (implemented; verification partial)

- Transcript dipusatkan dan dibatasi lebar bacanya; assistant tetap di kiri, user bubble terang di kanan.
- Model selector ditambahkan ke bar Composer memakai `availableModels`, `liveModel`, `changeModel`; tombol Config tetap tersedia.
- Tidak ada redesign branding atau perubahan navigasi global.
- `node --test` tanpa `tests/markdown-gfm.test.mjs`: 75/75 pass. Build belum berhasil: `npm run build` berakhir `vite: Permission denied`; full `npm test` 77/78 karena binary esbuild Windows di WSL.

**Acceptance:** user/assistant terlihat jelas; teks, tool rows, streaming, scroll-to-bottom, responsive widths, theme gelap/terang tidak rusak; perubahan diff hanya pada UI terkait.

### Phase 2 — Provider/model flow usability (Composer selector implemented; runtime error-path verification pending)

- Audit model picker/active model, provider settings, dan session boundaries.
- Composer selector sudah memakai state/model list dan handler `changeModel` yang sudah ada; handler menjalankan RPC `set_model`.
- Test selection success/failure dan secret isolation masih perlu divalidasi secara khusus.

**Acceptance:** model aktif ditunjukkan akurat, pilihan dikirim ke engine, error menjaga model lama, tidak ada fallback diam-diam.

### Phase 3 — Routing spike + architecture decision

- Ikuti request dari OMP config sampai upstream, identifikasi config knobs/RPC yang benar-benar ada.
- Bandingkan OMP native routing, proxy kompatibel existing, embedded Rust proxy.
- Tulis ADR ringkas berisi hasil eksperimen, dependency, security/performance trade-off dan keputusan.

**Acceptance:** fake upstream menerima streaming end-to-end dari OMP; hasil membuktikan request route, failure handling, dan tidak ada secret/body di logs. Tidak membangun proxy penuh tanpa hasil spike.

### Phase 4 — Dashboard MVP

- Tambah Dashboard view terpisah dari chat, memakai design system canoPi.
- Provider/Models panel lebih dulu; request telemetry hanya dari instrumentasi nyata; Kanban menampilkan source/scope.
- Bounded/redacted logs; tidak menyimpan prompt content secara default.

**Acceptance:** semua panel menampilkan data aktual dan empty/error states, bukan mock; keyboard/mouse navigation accessible.

### Phase 5 — OAuth per-provider + routing production

- Implementasikan koneksi OAuth satu provider per iterasi hanya setelah dokumentasi resmi, Terms, dan security review lolos.
- Implementasikan pilihan routing dari keputusan Phase 3, bukan karena asumsi RAM.
- Test pass-through streaming, reconnect, cancellation, limit/error handling, isolation credential, dan startup/shutdown.

**Acceptance:** dapat diulang tanpa memasukkan secret ke frontend persistence/log; provider lain tetap bekerja; tidak mengubah config OMP global tanpa consent.

### Phase 6 — Resource/performance verification

- Ukur idle, first session, long transcript, streaming, dashboard telemetry, engine idle/active secara terpisah.
- Bandingkan dengan competitor hanya pada OS/versi/workload yang sama dan laporkan metode serta hasil mentah.
- Tetapkan target setelah baseline; optimasi bottleneck yang terukur.

**Acceptance:** laporan reproduksibel, metrik per proses dan total app, no unsupported comparative claims.

## 8. Parallelization & Conflict Rules

- Parallel boleh untuk riset/read-only audits, docs/design critique, test planning yang independen.
- Source edit paralel hanya pada file/worktree terisolasi dan ownership file jelas. `CanoPi.jsx` ialah satu file besar dan highly dirty; jangan dua worker mengedit file itu bersamaan.
- Rust router, OAuth, Dashboard, dan UI belum dapat berjalan bersamaan secara langsung sebelum kontrak/data ownership ditetapkan. Urutan dependency: UI refinement dan model-picker audit dapat paralel; router spike independen; dashboard telemetry menunggu data contract; OAuth menunggu provider/legal feasibility.
- Setiap worker memakai configured `delegate_task` worker via 9Router. Untuk keputusan visual, gunakan Gemini 3.8 Flash melalui 9Router jika tersedia; jangan mengklaim provider/model sudah dipakai tanpa bukti runtime.
- Parent wajib review diff, menjalankan acceptance check sendiri, dan membedakan worker returned dari verified/accepted.

## 9. Non-goals

- Mengganti keseluruhan canoPi UI dengan clone pixel-perfect kompetitor.
- Mengubah canoPi menjadi VS Code fork.
- Menginstal Antigravity/ChatGPT, melakukan login atas nama Owner, atau menyentuh credential akun Owner.
- Merekayasa ulang OAuth private/undocumented atau menghindari aturan provider.
- Menjanjikan satu binary/one-process bila engine/runtime teknisnya tetap proses child.
- Mengubah profile OMP/9Router global, database/session, atau menghapus data existing tanpa izin.
- Mengklaim angka konsumsi RAM atau status rate limit tanpa pengukuran/data source.

## 10. Sumber

- **Source of truth implementasi:** repo canoPi WSL pada path di §4; status repo harus diperiksa ulang sebelum tiap edit.
- **Dokumen produk existing:** `docs/PRD.md`, `docs/PRD_V3_IMPLEMENTATION.md`, `README.md` pada repo. PRD ini menambahkan arah unified hub tanpa otomatis menghapus kontrak v3 yang tidak bertentangan.
- **Antigravity docs:** https://antigravity.google/docs/features/ (fitur dan perilaku yang dipublikasikan; bukan sumber angka RAM).
- **OpenAI Help:** https://help.openai.com/en/articles/6825453-chatgpt-release-notes (produk/fitur yang dipublikasikan; bukan sumber benchmark RAM).

---

**Keputusan utama:** bangun canoPi sebagai satu pengalaman provider-agnostic, chat-first dan ringan. Jangan menganggap “OAuth semua provider”, “router pasti embedded”, atau “RAM sekian kali lebih hemat” sebagai fakta. Buktikan routing dan performa dulu, pertahankan visual canoPi, lalu implementasikan per gate dengan verifikasi nyata.
'}); print('done')"