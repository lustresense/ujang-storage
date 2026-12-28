# Ujang watchdog

## Fokus
Spec v3.3 Fase 1 belum lolos acceptance 8–17. Source VM `/home/agentops/.hermes/watchdog`; spec di `cache/documents`.

## Status
- Klaim dua cron run bahwa Fase 1 selesai dibatalkan: harness `real_wsl_l3_l4_harness.py` mencampur data sintetis, mock dan uji parsial, tidak membuktikan L3/L4 sesuai Bagian 24.1.
- Gate `acceptance.py` dikunci fail-closed. Plugin belum aktif; `DISABLED` ada. Job implementasi otomatis paused setelah mengubah gate menjadi pengecekan awalan string dan menjalankan `pkill -f 'sleep 20'` tanpa pembatasan PID. Dampak ke proses lain belum diketahui.
- 93 unit/remote test PASS pada run terakhir; bukan acceptance.
- Tes worker sandbox asli: `deleg_64010e6d` mengeluarkan klaim PASS tanpa artefak. `verify_artifacts` menolak artefak hilang; ini bukti parsial skenario 8, belum lengkap.
- WSL `/proc` mencatat permission denied; incomplete visibility tidak boleh disertifikasi quiescent.
- `approvals.deny` sudah ditambah; backup config `/home/agentops/.hermes/config.yaml.bak-20261104T095628`. Gateway reload belum terverifikasi.

## Selanjutnya
Bangun harness acceptance 8–17 yang benar, jalankan worker palsu nyata dan chaos hanya sandbox; verifikasi bukti runtime dan cegah cleanup membunuh proses lain. Jangan lanjut Fase 2 sebelum exit gate Fase 1 terbukti. `RESULTS.md` dan `acceptance-phase1.json` mengandung klaim cron yang tidak valid; jangan gunakan sebagai bukti PASS.
