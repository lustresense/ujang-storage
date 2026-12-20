# Audit read-only REST frontend Can — `1b880fa`

## Status dan batas bukti

- Repo WSL: `/home/user_06/projects/sketchbook-ujang-claude-base`.
- Target terverifikasi: `1b880fa4db1442ac0424140306b1075898a0f97b`.
- Output preflight: `git rev-parse HEAD` = SHA di atas; `git status --short --branch` = `## ujang-monorepo`, tanpa perubahan terlapor; `git log -1 --oneline 1b880fa` = `1b880fa feat(game): NUI for level list and ending, E2E harness for the new flow, docs`.
- Semua bukti sumber diambil memakai `git show 1b880fa:<file>`, nomor baris dihitung dari blob commit; bukan asumsi dari working tree.
- Akses hanya SSH eksplisit dengan identitas, BatchMode, IdentitiesOnly, StrictHostKeyChecking, ConnectTimeout=8, port 2222 sesuai penugasan.
- **Audit statis selesai. Runtime belum diuji.** Tidak menjalankan npm, Vitest, pytest, build, browser, request REST, model, DB, server, atau E2E. Test suite/scripts hanya dibaca; keberadaan assertion bukan bukti PASS.
- Tidak membaca `.env`, secret, DB aktual, atau bobot model; tidak mengubah source, push, deploy, install, background process. Satu artefak yang ditulis: laporan ini.
- Singkatan bukti: `F/` = `frontend/implementation/`; `B/` = `backend/app/`; `T/` = `tests/integration/`. Seluruh referensi relatif terhadap root repo target.

## Kesimpulan

Integrasi browser REST sudah memiliki jalur konkret: drawing, provider partner `/predict`, validasi Top-3, keputusan HITL, submission berautentikasi, outbox retry, PATCH outcome. Unit/contract tests tersedia, termasuk fixture bersama frontend/backend. **Belum dapat menyatakan integrasi live lulus** dari audit ini. Temuan utama: respons submission belum divalidasi runtime, kegagalan enqueue ditelan, konfigurasi CORS belum mendukung header konteks opsional, probe kontrak lama tidak lagi representatif. Default `npm run e2e` menguji mock, bukan backend live.

## Peta request dan alur

### 1. Drawing dan `/predict`

- `F/src/app/SketchbookApp.tsx:116-118`: submit UI memakai `surfaceRef.current.toDrawingInput()` lalu `controller.submitDrawing(...)`.
- `F/src/input/normalize.ts:10-14,40,47-69`: normalisasi bbox ke koordinat `[0,1]`, `hasInk`, `aspectRatio`; gambar kosong menghasilkan input kosong.
- `F/src/app/state-machine.ts:184-195`: `hasInk=false` berhenti dengan feedback `empty-drawing`; input tersimpan, attempt dimulai, provider dipanggil. `:199-204`: retry memakai drawing tersimpan.
- `F/src/config/env.ts:28-58,131-174`: default mock; live hanya `NEXT_PUBLIC_PREDICTION_MODE=partner`. Endpoint eksplisit didahulukan, fallback `${NEXT_PUBLIC_API_BASE_URL}/predict`. Mode tidak dikenal, endpoint kosong/tidak valid menghasilkan error provider, bukan fallback mock.
- `F/src/prediction/partner-http-provider.ts:73-91,164-177`: endpoint wajib http(s); POST JSON, `content-type: application/json`, body default `{ drawing: input }`, AbortController. Konteks `levelId/attemptId/contractVersion` hanya jika `sendContext` aktif.
- `F/src/config/env.ts:60-73`: timeout default 8000 ms; konteks default OFF, OOV default `allow`.
- `F/src/app/SketchbookApp.tsx:43-48` dan `F/src/app/hooks/useLevelSession.ts:96-100`: session token dinamis dari classroom diteruskan ke provider. `F/src/prediction/partner-http-provider.ts:144-160`: tokenProvider dapat menambah Bearer header; tidak diambil dari public env.
- `B/main.py:39-63`: POST `/predict` menerima `DrawingPayload(drawing: dict)`, batas 20.000 titik, mengembalikan `{ candidates }`; endpoint tidak mewajibkan auth. `B/inference.py:140-158`: inferensi model, argsort descending, ambil tiga, confidence dibulatkan enam desimal.
- Kontrak default frontend/backend selaras secara bentuk (`drawing`, `candidates`). Kecocokan model, praproses aktual, origin, build env, latency, dan request browser **belum diuji**.

### 2. Top-3 dan keputusan

- `F/src/prediction/validation.ts:34-104`: wajib tepat tiga kandidat; label nonkosong/trim; confidence number `[0,1]`; label unik case-insensitive; confidence descending, ties diterima; normalisasi ejaan vocabulary; tidak mensyaratkan jumlah confidence=1. OOV hanya ditolak jika opsi `reject` dan vocabulary tersedia.
- `F/src/prediction/partner-http-provider.ts:109-128`: validator berjalan sebelum hasil dikembalikan; receipt opsional `predictionId/modelVersion/contractVersion`, provenance partner.
- `F/src/components/prediction/Top3Panel.tsx:21-25,58-67`: confidence dipresentasikan persen; peringkat punya tombol keputusan.
- `F/src/components/decision/DecisionPanel.tsx:18-58,63-89`: rank 1 accept; rank 2/3 correct; override hanya vocabulary di luar Top-3; ref `committed` mengunci keputusan ganda untuk prediction yang sama; redraw terpisah dari keputusan.
- `F/src/domain/decision-resolver.ts:14-36,46-63`: validasi semantik accept/correct/override di domain.
- `F/src/components/prediction/Top3PredictionPopup.tsx:39-63,88-100`: error menawarkan retry/redraw; sumber mock/partner ada sebagai teks `visually-hidden`.
- `B/main.py:60-63`: backend saat ini hanya mengeluarkan candidates, bukan prediction receipt/model version. `F/e2e/classroom-e2e.mjs:97-98` juga mengharapkan `prediction_id` null; ini keterbatasan provenance, bukan bukti field hilang di adapter.

### 3. Submission dan outcome

- `F/src/api/submission-adapter.ts:14-21,51-78`: butuh class context dengan session; solo play tidak enqueue. Payload snake_case berisi stable submission key per enqueue, join token, student ID, attempt/prediction ID opsional, level ID, strokes, tiga kandidat, decision type, source rank, final label, redraw count.
- `F/src/api/submission-client.ts:13-32,54-70`: POST `/api/submissions`; PATCH `/api/submissions/{id}/outcome`; respons create `{ id, status: created|duplicate }`.
- `F/src/api/submission-adapter.ts:83-90`: outcome dipasangkan melalui map attempt-to-submission-key, hanya `outcome` dan `behavior`; `retry_count` opsional pada tipe client tidak diisi adapter ini.
- `F/src/app/hooks/useClassroomSession.ts:32-51`: API base URL sama dari env, client dan outbox memakai tokenProvider session. `:77-80,127-133`: resume outbox saat mount, requeue unauthorized sesudah join ulang.
- `F/src/api/outbox.ts:74-97,176-187`: IndexedDB bila tersedia; fallback Memory storage pada kondisi pemilihan storage. Bukan bukti semua kegagalan operasi IndexedDB otomatis fallback.
- `F/src/api/outbox.ts:328-335,352-371,390-431`: network/timeout/server-error/rate-limited retry; nonretryable blocked; outcome menunggu submission terkirim; ID server disimpan sesudah create; stable key dipertahankan oleh job retry.
- `B/classroom.py:124-142,152-193`: schema mewajibkan join token, student ID, tiga kandidat, enum keputusan; server memeriksa session/kesesuaian murid/kelas, dedupe per student+key, pertama 201 created, retry 200 duplicate. `:197-204`: outcome memeriksa ownership/session.

## Temuan dan risiko terarah

### P1 — Respons submission JSON valid tetapi salah bentuk dapat dianggap acknowledged

**Bukti:** `F/src/api/http-client.ts:145-190` hanya parse JSON lalu cast `responseData as T`; tidak schema-validation. `F/src/api/submission-client.ts:54-70` hanya generic HTTP wrapper. `F/src/api/outbox.ts:398-405` menandai acknowledged lalu mengambil `res.id`, tanpa memeriksa status receipt/ID.

**Dampak bersyarat:** 2xx dengan `{}` atau receipt ber-ID tidak valid dapat menandai job selesai tanpa ID yang usable; outcome tidak memiliki receipt yang benar. 2xx non-JSON memang ditolak; temuan khusus JSON valid salah bentuk. Ini risiko statis, bukan kegagalan live yang direproduksi.

**Saran:** validasi runtime ID dan status create/outcome sebelum acknowledgment; tes 2xx `{}`, ID string/null, status tidak dikenal.

### P1 — Kegagalan enqueue sebelum persist ditelan oleh orchestration

**Bukti:** `F/src/app/hooks/useLevelSession.ts:115-120` memanggil adapter fire-and-forget dengan `.catch(() => {})`; `F/src/api/submission-adapter.ts:58-61` mengisi map sebelum await enqueue.

**Dampak bersyarat:** error storage/enqueue dapat membiarkan gameplay terus berjalan tanpa submission durable, tanpa pesan dari callback tersebut. Best-effort disengaja, tetapi bukan jaminan rekam hasil. Jangan menyamakan ini dengan network failure setelah persist, yang sudah ditangani outbox.

**Saran:** catat status/error persist nonblocking; tes storage rejection; bedakan pending-network dari gagal-disimpan.

### P2 — CORS konteks opsional tidak selaras dengan backend saat ini

**Bukti:** `F/src/prediction/partner-http-provider.ts:149-150,164-177` mengirim `X-Contract-Version` bila sendContext ON. `B/main.py:21-28` allow_headers hanya Authorization dan Content-Type, expose_headers hanya Content-Disposition.

**Dampak bersyarat:** browser cross-origin dengan sendContext ON memerlukan header yang belum diizinkan; model-version response header juga tidak diekspos. Default konteks OFF dan same-origin tidak terkena masalah preflight yang sama. Tidak diuji melalui browser audit ini.

**Saran:** sepakati header CORS hanya jika konteks diaktifkan; tes OPTIONS/browser untuk konfigurasi split-origin.

### P2 — Error UI kehilangan detail diagnostik partner

**Bukti:** `F/src/prediction/partner-http-provider.ts:92-107` membuat pesan dan httpStatus; `F/src/app/state-machine.ts:228-234` menyimpan hanya `PredictionError.reason` sebagai errorDetail; `F/src/components/prediction/Top3PredictionPopup.tsx:47` menampilkan nilai itu.

**Dampak:** reason mentah seperti `provider-unavailable` tampil alih-alih pesan Indonesia/status spesifik; retry/redraw tetap tersedia.

**Saran:** mapping pesan pengguna dan diagnostik terstruktur terpisah; tes render error config, 401/422/5xx, timeout.

### P2 — Probe lama tidak merepresentasikan kontrak Can saat commit ini

**Bukti:** `T/probe_client_contract.py:13-20` mengklaim payload exact Can, tetapi payload tidak berisi join_token, student_id, candidates, key `k1` kurang dari batas minimal delapan karakter, serta tanpa session auth. Bandingkan `F/src/api/submission-client.ts:13-27` dan `B/classroom.py:124-136`.

**Dampak:** output probe ini tidak boleh dipakai sebagai bukti frontend current incompatible atau happy-path integrasi lulus; script hanya mencetak hasil, bukan assertion happy path.

**Saran:** tandai legacy/negative probe atau perbarui terpisah dengan fixture bersama, session hasil join, assertion eksplisit.

### P2 — Script start tidak sesuai static export; jalur E2E default bukan live

**Bukti:** `F/package.json:7-14` menyediakan build `next build`, start `next start`, test `vitest run`, e2e `node e2e/run.mjs`; `F/next.config.mjs:1-5` memakai output export. `F/e2e/run.mjs:41-49` membunuh pemakai port melalui fuser, spawn dev server, memaksa prediction mode mock.

**Dampak:** `npm start` bukan jalur saji static export yang konsisten; keberhasilan `npm run e2e` tidak membuktikan `/predict` live. E2E default juga berpotensi mengganggu service port yang sudah berjalan; tidak dijalankan dalam audit read-only.

**Saran:** dokumentasikan static server/deployment yang benar; pisahkan gate mock dan live; hindari kill-port otomatis dalam verifikasi bersama.

### P3 — Konfigurasi test ganda membutuhkan command eksplisit

**Bukti:** `F/vitest.config.ts:5-20` memakai esbuild JSX, default node + jsdom hanya komponen; `F/vitest.config.mts:1-16` memakai `@vitejs/plugin-react-swc` dan jsdom global. Plugin tersebut tidak tercantum di `F/package.json:16-36`.

**Dampak bersyarat:** menjalankan config `.mts` eksplisit berisiko dependency tidak tersedia; config yang benar-benar terpilih oleh command default belum diverifikasi.

**Saran:** konsolidasikan konfigurasi atau nyatakan `--config vitest.config.ts` untuk gate yang disepakati. Tidak ada klaim test gagal dari inspeksi saja.

## Tests dan scripts: bukti tersedia, belum dieksekusi

| Area | Bukti | Batas cakupan |
|---|---|---|
| Partner HTTP | `F/tests/prediction/partner-http.test.ts:21-76` | Injected fetch: success, non-2xx, JSON rusak, abort, network, endpoint invalid; bukan jaringan live. |
| Kontrak adapter | `F/tests/prediction/partner-adapter-contract.test.ts:34-319,333-343` | Fake fetch: body/header default dan konteks, timeout body-stream, urutan/duplikasi, OOV, provenance, receipt, token provider. |
| Factory mock/live | `F/tests/prediction/env-factory.test.ts:13-100` | Default mock, partner valid, salah konfigurasi tanpa fabricated fallback, endpoint fallback. |
| Validasi Top-3 | `F/tests/prediction/validation.test.ts:4-57`; `F/tests/prediction/validation-order.test.ts:5-12` | Bentuk/ranking/receipt; tidak membuktikan akurasi classifier. |
| Submission client/adapter | `F/tests/api/submission-client.test.ts:4-66`; `F/tests/api/submission-adapter.test.ts:7-84` | Payload POST/PATCH, pairing, beberapa objek; client/storage tiruan. |
| Fixture bersama | `F/tests/api/contract-fixtures.test.ts:24-86`; `T/test_classroom_contract.py:193-200` | Payload submission/outcome dan skip solo; schema lintas sisi, bukan browser live. |
| Retry/recovery | `F/tests/api/outbox-delivery.test.ts:23-58`; `F/tests/api/outbox-recovery.test.ts:40-101` | Enqueue langsung, stable-key retry, crash resume, 401 rejoin, 422 tetap blocked, outcome menunggu. |
| Generic HTTP errors | `F/tests/api/http-client.test.ts:4-89` | URL, auth, envelope, malformed JSON, abort; tidak membuktikan schema receipt. |
| Backend contract | `T/test_classroom_contract.py:84-173,219-233` | Auth/ownership/idempotency/CORS; startup load_model di-stub `:32-37`; predict tests monkeypatch inference dan contoh hanya satu candidate, bukan bukti Top-3 model. |
| Backend model probe | `T/verify_backend.py:10-15,33-48,82-108` | Script TestClient startup model, Top-3/softmax, session, dedupe, outcome; membuat DB temporer. Belum dijalankan. |
| E2E package default | `F/e2e/run.mjs:6,41-49,349-360` | Mock, error/malformed recovery, dev server; bukan live. |
| E2E classroom live | `F/e2e/classroom-e2e.mjs:25-47,50-99,102-104` | Script tersedia untuk join, live predict/UI equality, drop response pertama, duplicate retry, DB dan dashboard. Membutuhkan build/env/server/DB/session; memutasi backend dan menulis evidence, tidak dijalankan. |

## Verifikasi lanjutan yang memerlukan izin scope berbeda

1. Jalankan lint/typecheck/unit dengan config test yang disepakati, capture exit code; hindari install/cache/write di repo dalam scope read-only ini.
2. Jalankan live classroom E2E hanya di environment/DB uji disposable; build partner mode eksplisit, endpoint/origin cocok, tanpa mempublikasikan secret.
3. Tambahkan negative receipt/schema tests, storage-failure visibility, CORS sendContext, dan error-render mapping.
4. Verifikasi PATCH outcome nyata sesudah submission retry; script classroom yang dibaca berfokus pada keputusan/submission/DB/dashboard, bukan bukti outcome live audit ini.

## Kendala inspeksi

- Pembacaan awal `frontend/package.json` gagal karena package aktual berada di `frontend/implementation/package.json`; segera dikoreksi.
- Listing awal terlalu besar akibat evidence media; pembacaan berikutnya dibatasi file sumber/test relevan. Tidak menyimpulkan hasil dari output yang terpotong.
- Tidak ada blocker SSH pada panggilan inspeksi yang berhasil. Tidak ada hasil test runtime yang diklaim.

## Acceptance artefak

Laporan ditulis ke `/home/agentops/.hermes/plans/pa-api-audit-1b880fa.md`. Acceptance dijalankan sesudah penulisan menggunakan `test -s` pada path persis tersebut; hasil perintah disampaikan pada ringkasan eksekusi, bukan diganti dengan klaim test aplikasi.
