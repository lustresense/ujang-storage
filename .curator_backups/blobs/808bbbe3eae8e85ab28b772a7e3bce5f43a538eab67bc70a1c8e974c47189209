# Monorepo Branch & Versioning Workflows

Pedoman strategi percabangan dan versioning saat bekerja multi-kontributor pada monorepo dengan batasan kepemilikan folder terpisah.

## 1. Masalah Utama: Tabrakan Versioning Global (M-030)
Pada monorepo dengan single-version global (`VERSION` + entri teratas `CHANGELOG.md`):
- Kontributor yang bekerja pada subproject terpisah (misal Can di `frontend/implementation/` vs Dias di `backend/` dan `frontend/admin/`) tidak akan mengalami konflik logika kode aplikasi.
- Namun, jika masing-masing pihak melakukan bump version (`python3 scripts/bump_version.py`) di branch terpisah, Git merge conflict dipastikan terjadi pada baris teratas `CHANGELOG.md` dan file `VERSION`.

## 2. Pilihan Alur Kerja (Workflow)

### Opsi A: Trunk-Based Development langsung di `main` (Direkomendasikan untuk Kolaborasi Aktif Harian)
- Semua kontributor bekerja dan commit langsung terhadap `main`.
- Sebelum mulai bekerja dan sebelum push:
  ```bash
  git pull --rebase origin main
  ```
- Jika ada penolakan non-fast-forward saat push (karena partner sudah push versi baru duluan):
  1. Jalankan `git pull --rebase origin main`.
  2. Saat muncul merge conflict di `CHANGELOG.md`: susun entri changelog terbaru di baris paling atas, sesuaikan versi pada `VERSION`, lalu pastikan valid dengan:
     ```bash
     python3 scripts/bump_version.py --check
     ```
  3. Lanjutkan rebase: `git add CHANGELOG.md VERSION && git rebase --continue`.
  4. Lakukan `git push origin main`.
- **Keuntungan**: Tidak ada akumulasi technical debt akibat branch lama yang tertinggal atau stale merge.

### Opsi B: Branch-Based dengan Bump-on-Merge
- Kontributor bekerja pada working branch (misal `ujang-monorepo`) untuk tiket/revisi harian.
- **Dilarang** melakukan bump `VERSION` dan `CHANGELOG.md` di setiap micro-commit dalam feature branch.
- Jalankan `python3 scripts/bump_version.py` satu kali saja saat seluruh batch tugas selesai diverifikasi dan siap digabungkan ke `main`.
- **Keuntungan**: Menghindari nomor versi palsu/paralel yang saling bentrok antar cabang.

## 3. Anti-Pattern: Branch Sprawl (Penyebaran Banyak Branch Aktif)
- Hindari mempertahankan 3 branch paralel secara bersamaan (misal `main`, `claude-monorepo`, dan `ujang-monorepo`).
- Branch kerja yang tugasnya sudah selesai dan terbukti verified wajib segera di-fast-forward / di-merge ke `main`, kemudian dipensiunkan agar tidak menciptakan fork riwayat yang redundan.

## 4. Bump Version Workflow untuk Batch Fitur (Minor Bump)

Saat batch revisi fitur selesai diverifikasi (test pass, TypeScript clean) dan siap di-push ke `main`:

### A. Commit implementasi di working branch (`ujang-monorepo`)
```bash
git add <changed_files>
git commit -m "<scope>: <deskripsi singkat> (REV-XX-XX)"
# WD-Lease: <task_id>/<gen>  # jika via Dalang
```

### B. Bump version minor via `bump_version.py` (di WSL repo root)
```bash
export PATH=/home/user_06/.nvm/versions/node/v20.20.2/bin:$PATH
cd /home/user_06/projects/sketchbook-ujang-claude-base
python3 scripts/bump_version.py \
  --type Fitur \
  --bump minor \
  --source "<ringkasan batch: REV-B03-001 s/d REV-B03-006>" \
  --evidence "vitest 30/30 pass (dream-loader, global-camera-cover, global-camera-wave-flow, landmarker-warmup), tsc clean" \
  --change "DreamLoader refactored: ticker loop continuous, stateRef fixed (TDZ), real NUI warmup subscription, morph trigger on ready/failed, z-index 99999, initial layout centered, Momo position fixed; SketchbookApp finish navigates to \"/\"; useRouteSync removed history.replaceState"
```
Output: versi baru (misal `0.16.0-alpha`) otomatis ditulis ke `VERSION`, `CHANGELOG.md`, `package.json`, `backend/app/main.py`.

### C. Commit version bump
```bash
git add VERSION CHANGELOG.md frontend/implementation/package.json backend/app/main.py frontend/admin/package.json
git commit -m "chore(release): bump monorepo version to 0.16.0-alpha (M-030)

WD-Lease: task-b03-06-dream-loader-nui/2"
```

### D. Push ke `main` dan sinkronkan `ujang-monorepo`
```bash
# Push working branch dulu
git push origin ujang-monorepo

# Checkout main, fast-forward merge, push
git checkout main
git merge --ff-only ujang-monorepo
git push origin main

# Kembali ke working branch, merge main agar tetap sync
git checkout ujang-monorepo
git merge --ff-only main
git push origin ujang-monorepo
```

### E. Update konteks proyek (VM111)
- `~/.hermes/project-notes/NOW/sketchbook-universe.md`: update versi, commit SHA, bukti verifikasi
- `~/.hermes/project-notes/INDEX.md`: update baris project (SHA, timestamp, ringkasan)
- `python3 ~/.hermes/scripts/session_registry_manager.py sync`