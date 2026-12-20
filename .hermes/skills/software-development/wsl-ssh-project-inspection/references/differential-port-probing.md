# Differential Port & Host Probing for Remote WSL

## Background
Saat koneksi SSH ke WSL (`port 2222`) mengalami `Connection timed out`, ada ambiguitas apakah:
1. Host Windows mati / offline dari LAN.
2. IP LAN Windows berubah (DHCP lease baru).
3. Windows Firewall me-reject/drop paket secara silent.
4. Portproxy `netsh` mati atau tidak listen di `0.0.0.0`.

## Probing Pattern

### 1. Differential Port Probe (LAN Windows)
Uji port native Windows yang selalu terbuka saat PC menyala (SMB 445):
```bash
nc -zv -w 2 10.252.173.211 445
```
- **Jika 445 open (SYN-ACK):** Host Windows 100% UP dan terhubung ke LAN yang sama. Masalah koneksi SSH murni ada pada konfigurasi port 2222 (Firewall profile atau portproxy binding), BUKAN kabel/host mati.
- **Jika 445 timeout:** Host Windows mati, tidur (sleep), atau IP LAN telah berubah.

### 2. NetBird Overlay Peer Handshake
Cek status peer NetBird untuk memverifikasi apakah PC Windows terhubung ke overlay mesh:
```bash
netbird status -d
```
Perhatikan bagian `Peers detail:` untuk host terkait (misal `deano.netbird.cloud`, `100.115.73.248`):
- `Status: Connected`
- `Last WireGuard handshake:` (jika beberapa menit lalu, mesin Windows sedang aktif online).

### 3. Timeout vs Connection Refused
- **`timed out: Operation now in progress`**: Paket SYN dikirim tapi tidak ada balasan sama sekali. Ini tanda pasti paket di-drop secara silent oleh packet filter / Windows Firewall.
- **`Connection refused`**: Paket SYN dibalas TCP RST. Berarti firewall mengizinkan paket masuk, tapi tidak ada proses yang mendengarkan (listen) di port tersebut.
