# Addendum audit AGY: readiness dan pemetaan fungsi

## Identitas dan batas
Audit statis lanjutan, tanpa eksekusi AGY, instalasi tool, konfigurasi produksi, kredensial, request Google, adapter atau deployment. Specimen utuh WSL `/home/user_06/.cache/agy-rea-audit/agy-specimen`, SHA-256 `01b063665007b7098116ac98015954d97ff49b7e3147086d75849c16e952ee0e`, sama dengan addendum 6.9.0. Hasil terdahulu tidak direset. REA 6.9.0; pemeriksaan readiness dilakukan di WSL. Ini specimen resmi unduhan v1.5.11, bukan terbukti executable terpasang.

## Tool readiness

- `command -v GoReSym goresym`: tidak ditemukan pada PATH. Pencarian terbatas lokasi umum `/opt`, `/usr/local/bin`, `~/projects/external`, `~/.local/bin` tidak menemukan executable GoReSym. Bukan bukti tidak ada di seluruh mesin.
- Ghidra, `ghidraRun`, `analyzeHeadless`: tidak ada di PATH atau lokasi umum yang diperiksa. Source bridge Ghidra di repo REA bukan instalasi Ghidra.
- REA capabilities: `analysis_provider_binding: null`; kandidat Ghidra status `unavailable`, `not_configured`, `GHIDRA_INSTALL_DIR is not set`; executable headless dan native decompiler tidak terdeteksi. Fitur grup yang tercantum sebagai `available` pada deskripsi kandidat bukan bukti provider terikat atau siap. Evidence `function-evidence/rea690-capabilities-function.json`.
- `objdump` dan `readelf` tersedia. `nm` melaporkan `no symbols` untuk simbol biasa; ini tidak menghilangkan metadata Go. `rizin`, `rz-bin`, `radare2`, `go` tidak ditemukan di PATH. Tidak menyimpulkan tool tidak ada di seluruh filesystem.

## Pemulihan fungsi: parsial, berhasil secara manual

Ini **bukan GoReSym atau hasil dekompilasi REA**. Dengan parsing manual metadata Go pada specimen, disertai `readelf` dan `objdump`, ditemukan kandidat header Go pc-line table di file offset `0x17c8360`, magic `f1ffffff`, lebar pointer 8. Tabel fungsi di file offset `0x3a8dfa8`; 192.069 entri terhitung. Pemeriksaan konsistensi sederhana pada semua entri: entry offset pada tabel sama dengan yang tercatat di record fungsi, nama berterminasi ditemukan, 0 gagal. Ini bukan validasi independen sempurna atas semua nama, boundary atau versi format Go.

Basis text diturunkan dari rangkaian relokasi ELF yang konsisten dengan struktur moduledata: `R_X86_64_RELATIVE` pada virtual `0xd712a80` menunjuk header `0x17c8360`; field `0xd712b20` menunjuk `0x716b080`. Address di bawah adalah VMA statis relatif image, bukan alamat runtime ASLR. Interpretasi layout moduledata masih perlu verifikasi GoReSym/Ghidra.

**Koreksi penting:** `manual-pclntab-map.json` adalah output awal dan VMA kandidat di dalamnya menggunakan `.text` start `0x716b000`, sehingga **terlalu rendah 0x80**. Jangan pakai alamat file itu. `manual-pclntab-corrected.json` dan `target-calls.json` menggunakan basis `0x716b080`. Record offset file dan nama pada output awal tetap tersimpan sebagai evidence historis. Fungsi berakhir diperkirakan dari entry berikutnya; gap/alignment dan fungsi terpisah tidak membuktikan batas semantik.

## Evidence fungsi dan call edges

`target-calls.json` berisi direct-call hasil GNU objdump, dengan tujuan dicocokkan ke entry tabel Go. `objdump-function-190454.txt` dan `objdump-function-190473.txt` adalah instruksi lengkap rentang entry-next-entry untuk fungsi berikut. Ini static, tidak membuktikan bahwa cabang dieksekusi, dan tidak mencakup indirect calls, tail calls, dynamic dispatch atau seluruh program.

| Fungsi (nama terpulih dari metadata) | Entry VMA | Bukti hubungan statis |
|---|---:|---|
| `jetski/cli/printmode/printmode.run` | `0xabfc960` | `0xabfd30b` direct call `newSession` `0xac02000` |
| sama | `0xabfc960` | `0xabfd76a` direct call `(*session).start` `0xac02920` |
| sama | `0xabfc960` | `0xabfd7c0` direct call `runStreamInput` `0xac04540` |
| sama | `0xabfc960` | `0xabfd814` direct call `(*session).runTurn` `0xac02d40` |
| `printmode.newSession` | `0xac02000` | `0xac021e5` direct call `store.NewManager` `0xa8616a0`; `0xac02259` ke `(*Manager).SetPermissionMode` `0xa82cc00`; `0xac024b3` ke `RefreshPermissionsV2` `0xa89f4c0` |
| `(*streamJSONEmitter).BeginTurn` | `0xabecf20` | entry cocok metadata; tidak ditemukan direct call di rentang yang diuji |

Nama adalah identitas yang tertanam, bukan source. Call edges di atas mendukung pemisahan lokal print-mode/session/store dan jalur turn/stream pada specimen, tetapi **belum membuktikan** implementasi penuh agent loop, siapa mengendalikan tool dispatcher, transport IPC atau jalur inference. Metadata mencakup nama `cortex`, `language_server` dan ACP; banyak berupa generated protobuf. Nama atau hit semata tidak membuktikan penggunaan runtime atau API eksternal. Hindari inferensi soal backend/credential.

## Interface dan kesimpulan

- Non-ACP headless dan stream-json adalah interface **terdokumentasi** pada `https://antigravity.google/docs/cli/headless`, bukan live-test terhadap akun.
- Internal `printmode`, session/store, ACP dan language-server symbol entries adalah **bukti statis internal**, bukan kontrak publik atau rekomendasi untuk memanggil protokol privat.
- Pemulihan nama dan beberapa direct references **berhasil secara parsial**. Call graph lokal terbatas dapat dibuat dengan objdump + pencocokan tabel; whole-program graph, dynamic edges dan execution reachability **belum diverifikasi**. Decompiler REA belum siap, tidak ada pseudocode.

## Analisis berikutnya

1. Verifikasi parsing metadata dan alamat menggunakan GoReSym yang kompatibel dengan Go build specimen dan/atau Ghidra secara terisolasi, setelah izin instalasi terpisah. Tidak mengubah konfigurasi produksi.
2. Mulai dari `(*session).runTurn` dan `runStreamInput`; ikuti direct calls ke store/dispatcher, catat call sites, batas fungsi dan indirect calls yang belum terselesaikan.
3. Telusuri secara selektif titik IPC dan inference dari call graph terbukti, bukan nama string. Bedakan generated protobuf dari implementasi dan tidak memanggil endpoint privat atau menyentuh akun.
4. Tentukan apakah tool calls bisa diserahkan ke OMP lewat **antarmuka resmi**; tetap pisahkan bukti dokumentasi, static reachability dan perilaku runtime yang belum diuji.

Evidence: `function-evidence/` (capabilities, metadata map, hasil calls dan output objdump). Hasil sebelumnya tetap tersimpan. Keterbatasan penting: parsing manual tanpa validasi provider independen, address statis PIE, parser mengasumsikan format header Go yang ditemukan, hanya tiga rentang fungsi dianalisis, belum ada pengukuran latency atau tes live.
