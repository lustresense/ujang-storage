# Troubleshooting SSH WSL Portproxy & Connection Drops

## Gejala
- `ping 10.252.173.211` sukses (TTL 128 = Windows host up).
- `ssh -p 2222 user_06@10.252.173.211` -> `Connection timed out` (bukan `Connection refused`).

## Penyebab
1. **Paket di-drop (Timeout):** Port 2222 di Windows tidak listen pada `0.0.0.0` (misal hanya `127.0.0.1`), atau Windows Firewall memblokir inbound port 2222 pada profil jaringan aktif (Public vs Private).
2. **WSL IP Berubah Pasca-Restart:** WSL2 mendapatkan IP internal virtual baru tiap reboot Windows. Rule portproxy lama masih mengarah ke IP WSL sebelumnya.
3. **SSHD WSL Belum Berjalan:** Service `ssh` di dalam WSL belum di-start otomatis saat WSL boot.

## Solusi (PowerShell Admin di Windows)
```powershell
# 1. Cek portproxy aktif
netsh interface portproxy show all

# 2. Update portproxy ke IP WSL terbaru
netsh interface portproxy add v4tov4 listenport=2222 listenaddress=0.0.0.0 connectport=22 connectaddress=$(wsl hostname -I).Trim()

# 3. Pastikan Firewall mengizinkan inbound port 2222
Get-NetFirewallRule -DisplayName "*2222*" | Select-Object Name, Enabled, Direction, Action
```

## Solusi di dalam WSL
```bash
sudo service ssh status
sudo service ssh start
```
