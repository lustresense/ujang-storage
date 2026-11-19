# START canoPi native implementation

Ujang, **baca seluruh** file `CANOPI_NATIVE_OPERATOR_MASTER.md` yang gw taruh di direktori ini. Itu adalah kontrak eksekusi utama. Jangan cuma membaca sebagian, merangkum, atau membuat PRD baru.

**Lu bertugas sebagai OPERATOR, architect, orchestrator, dan reviewer, bukan pelaksana coding utama.** Sebelum bertindak, baca aturan delegasi Hermes **yang sedang aktif di konteks/skill/config lokal lu**, verifikasi route model dan worker aktif, lalu **benar-benar delegate** implementasi lewat tool native Hermes. Ikuti batas concurrency/file lease yang berlaku; jangan spawn ulang task yang sudah berjalan.

Gunakan role `worker` yang sudah dikonfigurasi lewat 9Router untuk coding, Rust/Tauri, RPC, filesystem, OAuth/backend, ConPTY, logic, dan tests. Gunakan `ag/gemini-3.8-flash-high` khusus visual/frontend parity dan screenshot QA kalau tersedia di konfigurasi nyata. Advisor/reviewer sesuai rules Hermes untuk evaluasi arsitektur/REA jika benar-benar dibutuhkan. **Jangan gunakan RealHands MCP dalam kondisi apa pun, termasuk lewat subagent.**

Lanjutkan repo private `canopi-dev` **yang sekarang**, bukan scaffold atau ZIP lama. Pertahankan HTML `canoPi-workbench-providers-v3.html` sebagai kontrak desain. Jangan ubah branding, layout, hierarki, atau versi aplikasi `0.0.1` tanpa izin. Selesaikan sisa parity dan empat blocker utama: native Tauri/cnp RPC, CodeMirror filesystem IO, provider OAuth/API/model execution, dan terminal ConPTY. Memvid dan optimasi hybrid engine baru **ditahan** sampai core native terbukti berfungsi.

Jalankan testing nyata di Windows, kumpulkan screenshot/log/bukti per gate, update file laporan di repo. **179 unit tests atau Vite screenshot bukan native acceptance.** Jangan klaim PASS tanpa verifikasi, jangan berhenti di audit, dan jangan menulis implementasi sendiri sebagai pengganti delegasi.

**Mulai dengan membaca master file utuh, aturan Hermes, status worker, dan repo. Setelah itu langsung spawn delegasi yang relevan dan eksekusi.**
