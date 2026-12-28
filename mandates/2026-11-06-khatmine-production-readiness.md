# Mandat Persiapan Rilis Khatmine: PostgreSQL Hardening, Quran & Adhan Data, Capacitor & Server Deploy

## Instruksi PO (Verbatim)
"bodo amat dah gw mau siap publish ke user gitu lah kecuali oauth udah nanti gw set, asal semua fe be db semua jalur aman dan security jg sangat kuat apalagi buat db biar user ga bocor gas lah lu delegate"

## Rincian Langkah & Acceptance Criteria
1. **Langkah 1: Hardening Database PostgreSQL & Anti-Bocor (`apps/api/src/db`)**
   - Buat connection pool PostgreSQL (`apps/api/src/db/pool.ts`).
   - Gantikan in-memory store dengan PostgreSQL persistence store (`apps/api/src/db/store.ts`).
   - Query 100% parameterized, strict account isolation `WHERE account_id = $1` berbasis verified token (anti-IDOR, anti data leakage).
   - Test: `bun test ./apps/api/` pass exit 0.

2. **Langkah 2: Integrasi Al-Qur'an Resmi GitHub (`khatmine-data/quran-json`)**
   - Ambil dari `khatmine-data/quran-json/data/tanzil/uthmani.json` (teks Arab standar) dan `kemenag/quran.json` (terjemahan Kemenag RI).
   - Implementasikan domain reader & content loader di `packages/domain/src/quran/`.
   - Update UI `apps/client/src/features/quran/ReaderPage.tsx` & `QuranPage.tsx` agar menampilkan teks Al-Qur'an resmi.
   - Test: `bun test ./packages/domain/` pass exit 0.

3. **Langkah 3: Integrasi Jadwal Salat Offline Adhan (`khatmine-data/adhan-js`)**
   - Integrasikan library `adhan-js` resmi ke `packages/domain/src/prayer/calculate.ts`.
   - Gunakan parameter Kemenag RI (Subuh 20°, Isya 18°, ikhtiyat +2 menit).
   - Hubungkan ke UI `apps/client/src/features/prayer/PrayerPage.tsx` & `PrayerTimesList.tsx`.
   - Test: `bun test ./packages/domain/` pass exit 0.

4. **Langkah 4: Packaging Mobile Capacitor & Blueprint 1-Server (`apps/client` & `deploy`)**
   - Pasang dependencies Capacitor di `apps/client/package.json`.
   - Konfigurasi `apps/client/capacitor.config.ts`.
   - Siapkan blueprint konfigurasi 1-server aman di `deploy/`:
     * `deploy/khatmine-api.service` (Systemd sandbox).
     * `deploy/cloudflared-khatmine.yml` (Zero public ports, Cloudflare Tunnel ingress).
   - Test: `bun run build:client` pass exit 0.
