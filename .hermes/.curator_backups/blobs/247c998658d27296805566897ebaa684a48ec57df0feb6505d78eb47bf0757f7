# VM 111 Host File Hygiene & Organization Standard

Mandatory directory rules enforced on host VM 111 (`/home/agentops`).
Owner strictly forbids leaving loose screenshots, test harnesses, or probe scripts in root `$HOME`.

## 1. Directory Structure

| Artifact Type | Required Path | Forbidden Path |
|---|---|---|
| Screenshots / Captures | `/home/agentops/screenshots/<project>/` | `/home/agentops/*.png` |
| One-off Probes & Test Scripts | `/home/agentops/scratch/` | `/home/agentops/*.py`, `*.sh` |
| Backup Archives | `/home/agentops/backups/` | `/home/agentops/*.tar.gz`, `*.zip` |
| Persistent Tools | `/home/agentops/tools/` | `/home/agentops/*.py` |
| Documentation / Notes | `/home/agentops/docs/` | `/home/agentops/*.md` |

## 2. Playwright / Visual QA Scripts
Always ensure the output directory is created under `screenshots/`:
```python
from pathlib import Path

out_dir = Path("/home/agentops/screenshots/project_name")
out_dir.mkdir(parents=True, exist_ok=True)
await page.screenshot(path=str(out_dir / "01_screen.png"), full_page=True)
```

## 3. Throwaway Scripts & Probes
- All ad-hoc probe scripts, curl test harnesses, or temporary patchers must be created and executed inside `/home/agentops/scratch/`.
- Never execute or leave disposable scripts in `/home/agentops/`.

## 4. Telegram Media Delivery
When sending screenshot artifacts to the user via Telegram, reference the canonical path:
`MEDIA:/home/agentops/screenshots/<project_name>/<filename>.png`
