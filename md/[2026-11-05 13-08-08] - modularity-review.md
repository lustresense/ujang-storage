# Audit modularitas Khatmine: **40/100. Belum memenuhi acceptance migrasi.**

Source aktual punya pemisahan folder fitur dan scheduler TS yang bisa dieksekusi terisolasi. Blocker utama: ownership state/sync, isolasi akun, validasi runtime, duplikasi backend, correctness progres. Mengganti React/Astro dengan Preact/Bun saja tidak menyelesaikannya.

## 1. Scope, model, integritas audit

- Repo diperiksa langsung melalui `ssh wsl-khatmine COMMAND`.
- Path: `/home/user_06/projects/khatmine-astrojs/khatmine-astrojs`.
- Penilaian mencakup working tree aktual, termasuk WIP/untracked. Bukan hanya commit HEAD.
- Reviewer tunggal. Tidak ada subagent/model tambahan.
- Model requested: `cx/gpt-6.1-sol`.
- Model observed: metadata sesi menyatakan `cx/gpt-6.1-sol`, provider `custom`. Tidak tersedia telemetry provider untuk membuktikan model backend/billing setiap request. Tidak melakukan fallback.
- Tidak mengubah source, dependency, Git, service, deploy, atau dokumen proyek. Tidak membaca file `.env`, token, atau private key.
- Scratch audit hanya di `/home/agentops/.hermes/cache/khatmine-bun-plan/`. Harness dikirim melalui stdin SSH, tanpa menyalin checkout atau menulis file remote.

### Preflight dan postflight

Baseline diverifikasi, bukan diasumsikan:

```text
pwd:    /home/user_06/projects/khatmine-astrojs/khatmine-astrojs
.git:   directory
branch: can
HEAD:   79fecd2995b41f65f7fd67d8df8109b514cc6fd5
status: ## can...origin/can
```

| Pemeriksaan | Sebelum | Sesudah |
|---|---:|---:|
| Tracked modified, entri status | 15 | 15 |
| Untracked, entri status¹ | 13 | 13 |
| Branch/HEAD | Sama | Sama |
| `git diff --check` | Exit 0 | Exit 0 |

¹ Direktori untracked dihitung sebagai entri status, bukan jumlah seluruh file. Daftar status awal/akhir identik. Ini membuktikan kesamaan status Git, bukan snapshot hash seluruh WIP.

## 2. Nilai aktual

Skor merupakan judgement arsitektur berbasis bukti berikut, bukan hasil coverage otomatis.

| Kategori | Nilai | Dasar |
|---|---:|---|
| Domain boundaries | **11/20** | Folder fitur tersedia; khatam mulai diekstrak. Domain masih memakai aggregate state/UI metadata; backend belum punya service boundary tunggal. |
| Dependency direction/cycles | **12/20** | Tidak ditemukan `shared → features` atau siklus static value imports dalam scope analisis. Masih ada feature coupling, barrel lebar, tiga implementasi API. |
| State/side-effect ownership | **5/20** | God Context, lost update, antrean tidak terikat akun, merge snapshot tanpa revision/conflict policy. |
| Contracts/runtime validation | **5/15** | Ada validasi scalar API dan clamp reader. Nested schedule/storage/queue/API response belum tervalidasi memadai. |
| Testability/tests | **2/15** | Scheduler dapat diuji terisolasi; tidak ditemukan test aplikasi di `src`/`backend`, script test root/backend tidak ada. |
| Cohesion/public APIs | **5/10** | Komponen dashboard dipecah; shared API tetap mencampur domain, UI, auth, transport, catalog, sync. |
| **Total** | **40/100** | **Belum accepted.** |

## 3. Findings: Critical/High

### A1. **Critical bersyarat: Express mengizinkan mock auth di production**

**Bukti**

- `backend/src/middleware/auth.js:64-78`: `env.authMode === 'mock'` langsung menerima identitas header/body, tanpa production guard.
- `backend/src/config/env.js:9`: mode berasal dari konfigurasi.
- Berbeda dengan `src/db/auth.ts:24-35`, yang menolak mode non-Firebase di production.

**Probe aktual, middleware terisolasi**

```text
production+mock, tanpa credential:
{"next":true}
```

**Dampak:** bila backend Express dijalankan production dengan mode mock, pemanggil dapat menentukan identitas akun.

**Batas klaim:** konfigurasi/deployment aktif tidak diperiksa. Tidak menyatakan production saat ini tereksploitasi.

**Minimal remediation:** satu auth authority; production fail-closed saat startup; mock hanya adapter development/test.

---

### A2. **High: antrean offline dapat direplay ke akun lain**

**Bukti**

- `src/shared/hooks/useSyncEngine.ts:18-35`: satu key global `khatmine_pendingSync`.
- `src/shared/types/index.ts:176-180`: item antrean tidak menyimpan owner UID.
- `src/shared/hooks/useSyncEngine.ts:93-107`: payload dikirim menggunakan user/token pemroses saat ini.
- `src/shared/context/KhatmineContext.tsx:198-215`: pergantian user memulai initial sync.
- `src/shared/context/AuthContext.tsx:82-89`: sign-out tidak mereset domain state/queue.

**Probe source aktual, storage/API mock**

```json
[{
  "uid": "B",
  "payload": {
    "currentPage": 17,
    "checklist": {"A_private": true}
  }
}]
```

Antrean fixture milik konteks akun A dikirim sebagai B.

**Dampak:** pencampuran data antar-akun, overwrite progres. Risiko juga terdapat pada state lokal global yang bertahan setelah sign-out.

**Minimal remediation:** namespace storage/outbox per UID; guest migration eksplisit; pergantian akun membatalkan request lama dan mengganti store aktif. Jangan otomatis mengadopsi payload akun sebelumnya.

---

### A3. **High: stale closure menghilangkan update checklist**

**Bukti**

- `src/shared/context/KhatmineContext.tsx:300-319`: `toggleSession` membentuk seluruh `next` dari captured `state`, lalu `setState(next)`.

**Probe callback aktual, dua pemanggilan sebelum rerender**

```text
toggleSession("0_Subuh")
toggleSession("0_Isya")

finalChecked: {"0_Isya":true}
sent: [{"0_Subuh":true},{"0_Isya":true}]
```

Update pertama hilang. Ini reproduksi callback terisolasi, bukan browser E2E.

**Minimal remediation:** reducer/functional transitions untuk nested updates; persist/sync berdasarkan revision hasil commit. Hindari side effect jaringan di dalam state updater.

---

### A4. **High: multi-device sync masih overwrite snapshot, belum conflict-safe**

**Bukti**

- `src/pages/api/progress.ts:104-116`: seluruh `checklist_json` diganti `EXCLUDED.checklist_json`.
- `backend/src/routes/progress.routes.js:58-76`: perilaku sama.
- `src/shared/hooks/useSyncEngine.ts:174-180`: merge awal mengutamakan key remote terhadap captured local snapshot.
- `src/shared/context/KhatmineContext.tsx:207-212`: hasil async kemudian dihamparkan ke state terbaru, tanpa revision guard.
- `src/shared/hooks/useSyncEngine.ts:203-205`: profile/progress disimpan sebagai request terpisah.
- `src/pages/api/sync.ts:46-111`: profile dan progress tidak berada dalam satu transaksi keseluruhan.

**Dampak:** device terakhir dapat membatalkan perubahan device lain; respons login terlambat dapat menimpa edit baru; profile/progress dapat tersimpan parsial.

**Minimal remediation:** revision/conflict contract, stable operation ID, retry idempotent, transactional unit untuk perubahan yang harus atomik. Tentukan semantics toggle/uncheck/delete, bukan sekadar merge boolean.

---

### A5. **High: persisted schedule invalid diterima, lalu consumer crash**

**Bukti**

- `src/shared/utils/storage.ts:5`: valid jika hanya object dengan `schedule` array nonkosong.
- `src/shared/utils/storage.ts:8`: semua properti input langsung disalin.
- `src/shared/utils/storage.ts:13-14`: checklist/cart hanya diperiksa sebagai object, lalu di-cast.
- `src/shared/domain/khatam/scheduler.ts:136-137`: consumer mengasumsikan setiap day memiliki `sessions`.

**Probe aktual**

```text
input result: {"schedule":[{}]}
validator: diterima

calculateProgress:
TypeError Cannot read properties of undefined (reading 'forEach')
```

`name: 7`, `total: {bad:true}`, nilai checklist string, quantity cart string juga lolos.

**Batas validasi lain**

- `src/pages/api/profile.ts:149-156`: memeriksa scalar dan panjang array, bukan keseluruhan nested `planResult/customSlots`.
- `src/shared/services/apiClient.ts:47-57`: JSON response langsung di-cast ke `T`.
- `src/shared/hooks/useSyncEngine.ts:22-25`: queue JSON langsung di-cast.
- `src/db/schema.sql:18-19,28-31`: JSONB tidak mempunyai nested shape constraints.

**Minimal remediation:** schema version, parser allowlist, nested validation, migrasi legacy, recovery invalid data. Terapkan contract yang sama pada persistence, API boundary, dan domain input.

---

### A6. **High: “progres hari ini” memakai posisi awal membaca**

**Bukti**

- `src/features/dashboard/DashboardPage.tsx:37,60-63`: `Number(state.current)` diteruskan sebagai `current`.
- `src/features/dashboard/HeroFocusCard.tsx:12-16`: nilai tersebut dihitung sebagai halaman selesai hari ini.
- `src/shared/domain/khatam/scheduler.ts:57-59,86`: `state.current` sebenarnya posisi awal untuk menghitung sisa/rentang rencana.
- `src/shared/context/KhatmineContext.tsx:302-317`: checklist berubah, posisi tersebut tidak dihitung ulang sebagai progres harian.

**Dampak:** pembaca yang mulai dari halaman tinggi bisa langsung melihat target harian tercapai tanpa menyelesaikan sesi hari ini.

**Minimal remediation:** selector progres harian dari schedule tanggal aktif dan checklist; pisahkan `startingPage`, `lastReadPage`, `completedPagesToday`.

---

### A7. **High: kepemilikan backend/auth terduplikasi, perilaku keamanan berbeda**

**Bukti**

Tiga implementasi API berada dalam checkout yang sama:

- Astro: `src/pages/api/profile.ts:1-3,123-164`.
- Next legacy: `src/app/api/profile/route.ts:1-3,123-162`.
- Express: `backend/src/routes/profile.routes.js:1-4,112-130`.

Perbedaan nyata:

- Auth production guard berbeda: A1.
- Express audience check opsional, issuer prefix luas: `backend/src/middleware/auth.js:29-40`.
- Validator Astro lebih ketat dibanding Express profile handler.
- Astro demo order menolak production/DB failure: `src/pages/api/catalog/orders.ts:7-10,58-62`.
- Express demo order tetap mengembalikan `201` setelah DB error: `backend/src/routes/catalog.routes.js:64-81`.
- Schema SQL frontend/backend terverifikasi identik byte-for-byte, tetapi tetap dua sumber fisik.

**Dampak:** memilih jalur backend berbeda mengubah auth, validation, dan kebenaran respons.

**Minimal remediation:** satu application/service layer, satu auth policy, satu migration/schema authority. Adapter HTTP tidak memiliki SQL/business logic sendiri.

---

### A8. **High, readiness: Quran/salat aktual belum terintegrasi; bookmark tidak masuk kontrak sync**

**Bukti**

- `src/features/quran/ReaderPage.tsx:68-75`: teks mushaf hardcoded; `page` hanya mengubah label, bukan konten ayat.
- `src/features/quran/QuranPage.tsx:21,32-42`: seluruh kitab membuka route reader yang sama, tanpa identitas kitab.
- `src/features/prayer/prayerService.ts:2-7`: waktu salat demo tetap.
- `src/features/prayer/QiblaFinder.tsx:5-17`: heading dari state demo.
- `src/shared/services/apiClient.ts:29-35`: kontrak progres tidak memiliki `readerPage/bookmarkedPages`.
- `src/shared/hooks/useSyncEngine.ts:139-180`: restore cloud tidak memuat keduanya.
- `src/db/schema.sql:24-31`: schema progress tidak menyediakan field bookmark/reader.

**Dampak:** belum memenuhi kebutuhan Quran 604 halaman aktual, salat aktual, bookmark multi-device. Ini gap penerimaan target, bukan tuduhan demo disamarkan: halaman salat/dashboard memang memberi disclaimer.

**Minimal remediation:** repository Quran offline dengan identitas corpus/page; bookmark entity stabil; prayer calculation service universal dengan input tanggal/lokasi/zona/metode. UI hanya presentasi.

## 4. Findings Medium

| Temuan | Bukti | Remediation minimal |
|---|---|---|
| **God Context masih nyata** | `src/shared/context/KhatmineContext.tsx:91-120,126-154,262-423` menggabungkan plan, reader, bookmark, cart, checkout, preferences, toast, catalog, auth-driven sync. Semua diekspos melalui satu value `:425-490`. | Pisahkan domain state/actions; persistence/sync adapter di luar domain; provider composition di app. |
| **Route registry baru parsial** | Metadata terpusat `src/shared/routes.ts:13-134`; route elements masih manual `src/app/AstroApp.tsx:53-64`; legacy guard berbeda `src/app/(app)/layout.tsx:16-26`. | App-owned registry menghubungkan metadata, elements, guards; uji parity. Jangan letakkan imports fitur kembali dalam `shared`. |
| **Feature coupling melalui onboarding** | `src/features/schedule/SchedulePage.tsx:12-17`, `src/features/account/AccountPage.tsx:11`; onboarding barrel `src/features/onboarding/index.ts:1-8` sekaligus mengekspor domain facade dan UI. Dashboard memakai layout internal onboarding `src/features/dashboard/DashboardPage.tsx:8`. | Consumer impor domain langsung; pindahkan layout netral hanya bila memang lintas fitur. |
| **Domain masih bergantung aggregate/UI-oriented types** | `src/shared/domain/khatam/scheduler.ts:1-3,51-55`; profile definition memuat `IconName` pada `src/shared/types/index.ts:59-62`. | Domain input/result mandiri; metadata ikon di UI mapping. |
| **Public API shared terlalu lebar** | `src/shared/index.ts:1-28` mengekspor UI, data, auth, context, transport, sync, domain sekaligus. | Entry point per domain/platform; hindari global barrel untuk semua concern. |
| **i18n tidak konsisten** | `src/shared/routes.ts:80,89,98` memakai `tQuran/tPrayer`; dictionary fallback `src/shared/i18n/translations.ts:445` mengembalikan key. Probe mengonfirmasi key tampil mentah pada kedua bahasa. Dashboard/prayer hardcoded: `src/features/dashboard/DashboardPage.tsx:47-56`, `src/features/prayer/PrayerPage.tsx:15-24`. | Typed translation keys; parity test ID/EN; label presentasi bukan identity domain. |
| **Hari tidak dibatasi integer/finite di client** | `src/features/onboarding/scheduleBuilder.ts:32-35`; scheduler `src/shared/domain/khatam/scheduler.ts:65-70,83`. Probe `days='1.5'` menghasilkan `days=1.5`, dua baris. | Validasi integer, finite, batas maksimum di domain, bukan HTML saja. |
| **Session identity memakai nama** | `src/shared/domain/khatam/scheduler.ts:138`; `src/features/schedule/SchedulePage.tsx:164`. Probe dua custom slot bernama sama membuat satu checklist key menyelesaikan keduanya. | Stable session/slot IDs; validasi uniqueness; migrasi key lama. |
| **Scheduler membaca clock global** | `src/shared/domain/khatam/scheduler.ts:67,158-163`. | Injeksi tanggal/zona melalui input agar deterministik lintas web/WebView/test. |
| **Ringkasan salat terduplikasi** | Dashboard hardcoded Subuh `04:32`: `src/features/dashboard/PrayerGlanceBanner.tsx:20-28`; service memilih upcoming: `src/features/prayer/prayerService.ts:5-7`. | Satu service/selector, dua view. |

## 5. Verifikasi klaim terdahulu

| Klaim | Hasil audit |
|---|---|
| Folder ini bukan repo Git | **Tidak berlaku pada kondisi aktual.** `.git`, branch, HEAD berhasil diverifikasi. |
| `shared → features` inversion masih ada | **Tidak ditemukan sekarang** dalam static import/export graph `src` + `backend/src`. Context mengimpor domain lokal: `src/shared/context/KhatmineContext.tsx:12`. |
| Ada dependency cycle | **Tidak ditemukan** pada static value-import graph yang dianalisis. Bukan bukti seluruh runtime/package bebas cycle. |
| Scheduler sudah diekstrak | **Benar.** `src/shared/domain/khatam/scheduler.ts`; compatibility re-export masih ada di `src/features/onboarding/scheduleBuilder.ts:8-18`. |
| Pembagian sesi selalu kehilangan halaman akibat rounding | **Tidak terbukti untuk kasus normal.** Probe 604 halaman/30 hari: total day pages **604**, total session pages **604**. Algoritme remainder: `scheduler.ts:89-108`. |
| Custom schedule seluruhnya aman | **Belum.** Empty slots menghasilkan total session **0** untuk sisa **604**; duplicate names berbagi checklist key. Kasus all-zero weights dengan slot nonkosong justru fallback membagi halaman, bukan kehilangan total. |
| Route registry sudah menjadi satu sumber penuh | **Sebagian.** Metadata/navigation terpusat; mounting route dan legacy guard belum. |
| Test sudah ada | **Ada pada subtree upstream data**, misalnya `khatmine-data/adhan-js/test/adhan.test.ts`; **tidak ditemukan test aplikasi** di `src`/`backend`. Test upstream bukan coverage integrasi Khatmine. |
| Bun tidak terpasang | **Tidak dapat disimpulkan.** Tidak ditemukan di PATH noninteractive atau dua lokasi kandidat yang dicek. Tidak melakukan pencarian seluruh host. |
| Target Preact/Capacitor/Bun sudah terwujud | **Belum pada aplikasi utama.** `package.json:7-10,21-33`, `astro.config.mjs:1-8`, `tsconfig.json:15-16` masih Astro/React. Konfigurasi Capacitor/native projects/Bun lock/config tidak ditemukan di root. |

## 6. Pemeriksaan yang benar-benar dijalankan

| Pemeriksaan | Hasil / batas |
|---|---|
| Static import graph | **114 file**, **298 local edges**; tidak ada `shared → features`; tidak ada multi-file value-import SCC. CSS/external package resolution bukan cakupan graph. |
| TypeScript in-memory | **102 root files, 0 diagnostics**, TypeScript **5.9.3**; mencakup `.astro/types.d.ts` existing dan TS/TSX `src`. `noEmit`, incremental/composite nonaktif. Bukan full repo typecheck atau `astro check`. |
| Backend syntax | `node --check`: **13 file PASS**. Tidak memulai app/DB. |
| Source probes | Validator crash, stale update, cross-account queue replay, production mock-auth acceptance, scheduler invariants/edge cases, missing i18n keys terobservasi. |
| Git whitespace | `git diff --check`: **exit 0**, sebelum/sesudah. |

Harness awal sempat gagal karena callback TS belum ditranspile; diperbaiki hanya di scratch, rerun sukses. Typecheck awal tanpa deklarasi generated Astro menghasilkan diagnostic lingkungan; setelah deklarasi existing dimasukkan, hasil 0. Tidak mengubah source untuk meloloskan pemeriksaan.

**Tidak diuji:** browser E2E, React scheduling nyata, Android/iOS/Capacitor, Bun runtime, Firebase/token endpoint live, DB/transaksi aktual, request HTTP layanan aktif, multi-device nyata, integritas corpus 604 halaman, offline asset loading, performance, build/install.

## 7. Urutan remediation untuk planner

1. **Bekukan contracts dan identity.** Definisikan plan/session/bookmark IDs, account ownership, storage version, revision/conflict semantics, nested schemas. Ini prasyarat persistence/sync berikutnya.
2. **Tutup security dan data-loss blockers.** Production auth fail-closed; account-scoped storage/outbox; pembatalan request saat account switch; reducer transitions tanpa stale snapshot.
3. **Satukan domain dan backend authority.** Domain TS universal, framework-free. Satu service layer/auth policy/schema authority; adapter HTTP tidak menggandakan SQL/business logic.
4. **Benahi sync consistency.** Idempotent operations, revision conflict handling, tombstones/delete semantics, atomicity yang eksplisit; round-trip bookmark/reader.
5. **Benahi correctness domain/UI.** Progres harian dari sesi hari aktif; integer/bounded schedule input; stable slot IDs; invalid-state recovery.
6. **Integrasikan Quran dan salat offline.** Corpus repository dan prayer service di client universal; adapter storage/assets sesuai browser/Capacitor. Jangan memindahkan offline core ke backend.
7. **Migrasikan shell/tooling.** Preact untuk UI; Capacitor untuk native container/bridge; Bun untuk backend/runtime/package tooling/test. **Bun bukan runtime browser/WebView. Capacitor bukan UI framework.**
8. **Konsolidasikan routes, entry points, i18n; ulangi audit.** Legacy hanya dinonaktifkan/dihapus setelah consumer dan parity terverifikasi.

### Acceptance setelah migrasi

- **≥90/100 dengan rubric yang sama**, bukan skor yang dijanjikan.
- **Tidak ada Critical/High architecture bug belum tuntas.**
- Test wajib: account isolation, same-tick updates, invalid persistence recovery, schema migration, conflict/retry/idempotency, bookmark sync, route parity, i18n parity, schedule conservation/IDs.
- Verifikasi runtime browser serta Android/iOS; offline Quran/salat benar-benar bekerja.
- Bun backend/tooling/test dibuktikan melalui eksekusi aktual, bukan perubahan manifest.

**Confidence:** tinggi untuk temuan source dan probe terisolasi; sedang untuk penilaian modularitas keseluruhan; deployment/native/Bun readiness belum dibuktikan. Audit read-only selesai. Tidak ada implementasi dilanjutkan.
