# Mandat Migrasi & Modularisasi Tech Stack Khatmine (Preact + Capacitor + Bun)

## Instruksi PO (Verbatim)
"gw mau lanjutin ini, terus Sekarang gue mau lo jadi orkestrasi di sini ya. Lo implementasi semua yang udah dilakukan dua worker itu. Oke, gue tunggu sekarang. jadi migrasi dan modularisasi pake techstack baru, techstack lama yang ga dipake hapus aja. spawn worker sebanyak mungkin dengan dependensi yang lu perhatiin, lu orkestrasi di sini. model hanya terbatas kea config.yaml, 9router/worker buat logic dan gemini 3.8 flash low kalo visual. gas!"

## Rincian Langkah & Kriteria Selesai Terverifikasi
1. **Langkah 1: Setup Workspace Monorepo Bun & Konfigurasi Dasar**
   - Buat root `package.json` workspaces (`apps/*`, `packages/*`), `bunfig.toml`, `tsconfig.base.json`.
   - Kriteria: `bun --version` valid (1.4.4), workspace terdeteksi dan tidak error.

2. **Langkah 2: Ekstraksi Pure Domain Khatam (`packages/domain`)**
   - Pindahkan scheduler khatam, kalkulasi progress, dan calendar helper ke `packages/domain/src/`.
   - Domain murni TypeScript tanpa dependensi Astro, UI DOM, atau DB.
   - Kriteria: Unit test scheduler berjalan via `bun test` dan output jadwal 100% identik dengan baseline.

3. **Langkah 3: Pembuatan Kontrak & Platform Ports (`packages/contracts`, `packages/platform`)**
   - Buat schema validation envelope (identity, sync, progress) dan interface abstraction untuk storage & auth.
   - Selesaikan temuan High A2 (isolasi sync outbox per account UID, tidak ada replay antar-akun).
   - Kriteria: Unit test codec/contracts lulus.

4. **Langkah 4: Pembangunan Canonical API Bun (`apps/api`)**
   - Siapkan backend API berbasis Bun + PostgreSQL pool.
   - Selesaikan temuan Critical A1 (fail-closed token verification, larang mock auth di production).
   - Kriteria: API route health & auth check lulus dengan test runner Bun.

5. **Langkah 5: Scaffold Client Preact + Vite (`apps/client`) & Migrasi Fitur**
   - Setup Preact Vite bundler, porting seluruh fitur UI (`features/dashboard`, `features/onboarding`, `features/prayer`, `features/quran`, `features/schedule`, `shared/components/ui`).
   - Selesaikan temuan High A3 (hilangkan stale closure lost update pada toggle session/checklist).
   - Hapus dependency / file peninggalan Astro/Crux yang tidak dipakai lagi.
   - Kriteria: `bun run build:client` berhasil (Vite bundle output di dist) dan UI parity terjaga.

6. **Langkah 6: Verifikasi Akhir, Typecheck, dan Rescore Modularitas**
   - Jalankan typecheck per workspace (`tsc --noEmit`).
   - Jalankan seluruh unit & regression test.
   - Kriteria: Typecheck clean, semua test pass, status git dicatat dengan rapi.
