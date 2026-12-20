# Portproxy & SSH WSL Resolution Playbook

Reference diagnostic and resolution playbook when VM 111 cannot reach WSL SSH on port 2222.

## Quick Diagnostic Tree
1. **Host Ping (`ping 10.252.173.211`):**
   - FAIL: PC Windows is off, asleep, or disconnected from LAN.
   - PASS: Windows network stack is active.
2. **Port Check (`nc -zv -w 2 10.252.173.211 2222`):**
   - `Connection timed out`: Packet dropped by Windows Firewall OR portproxy rule not listening on `0.0.0.0`.
   - `Connection succeeded`: Windows TCP socket is open.
3. **Banner Exchange (`ssh -v -p 2222 user_06@10.252.173.211`):**
   - `Connection timed out during banner exchange`: Windows port 2222 accepted TCP, but cannot forward to WSL IP (WSL rebooted and got a new dynamic IP, or WSL SSH daemon is stopped).

## PowerShell Administrator Commands (Windows Host)
Must run in an **Elevated (Administrator)** PowerShell console:
```powershell
# 1. Inspect existing mapping
netsh interface portproxy show all

# 2. Get current WSL IP and reset mapping to 0.0.0.0
$wslIp = (wsl hostname -I).Trim().Split()[0]
netsh interface portproxy delete v4tov4 listenport=2222 listenaddress=0.0.0.0
netsh interface portproxy add v4tov4 listenport=2222 listenaddress=0.0.0.0 connectport=22 connectaddress=$wslIp

# 3. CRITICAL: Restart IP Helper service (without this, Windows will NOT bind the socket!)
Restart-Service iphlpsvc

# 4. Verify socket is LISTENING
netstat -ano | findstr :2222

# 5. Ensure Inbound Firewall allows port 2222
New-NetFirewallRule -DisplayName "WSL-SSH-2222" -Direction Inbound -Action Allow -Protocol TCP -LocalPort 2222 -Profile Any -ErrorAction SilentlyContinue
```

## Inside WSL (Ubuntu / Debian)
```bash
# Restart SSH daemon
sudo service ssh restart
sudo service ssh status

# Confirm local WSL IP
hostname -I
```
