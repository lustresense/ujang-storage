# SSH & Windows PowerShell Execution Quirks (VM -> Windows -> WSL)

Diadopsi: 2026-10-27 per pengalaman eksekusi subagent & remote inspection.

## 1. Topologi Akses
- VM 111 (`agentops`) -> SSH Windows host (`pa-windows`, port 22) -> WSL2 Ubuntu (`user_06`).
- Jalur kanonik: `ssh -o BatchMode=yes -o ConnectTimeout=8 pa-windows 'wsl.exe -d Ubuntu -u user_06 -- COMMAND'`

## 2. Jebakan Sintaks PowerShell (Host Windows)
- **Dilarang memakai `||` atau `&&` langsung di string SSH jika dieksekusi oleh PowerShell default:**
  PowerShell akan error: `The token '||' is not a valid statement separator in this version`.
- Hindari multiline string quoting manual yang rentan escaping shell Windows.

## 3. Pola Eksekusi Python Base64 (Terbukti Aman & Stabil)
Untuk skrip inspeksi kompleks atau multiline, bungkus dalam Python base64:
```python
import base64, shlex
script = """# multiline Python run on WSL
import pathlib, subprocess
...
"""
b = base64.b64encode(script.encode()).decode()
remote = 'wsl.exe -d Ubuntu -u user_06 -- python3 -c "import base64;exec(base64.b64decode(\'' + b + '\'))"'
cmd = 'ssh -o BatchMode=yes -o ConnectTimeout=8 pa-windows ' + shlex.quote(remote)
# execute via hermes terminal
```

## 4. Subagent Traps
- Subagent Hermes sering salah mengira path WSL (`/home/user_06/...`) ada di filesystem lokal VM.
- Setiap delegasi inspeksi/eksekusi WSL wajib secara eksplisit menyertakan instruksi remote SSH, melarang pencarian di `/home/agentops/scratch` atau root VM.
