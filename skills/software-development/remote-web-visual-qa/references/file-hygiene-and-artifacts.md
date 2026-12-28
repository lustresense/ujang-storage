# Visual QA File & Directory Hygiene

Guidelines to avoid host directory pollution during automated browser/visual QA on VM 111.

## 1. Screenshots Directory
- **Rule**: NEVER save screenshots (`*.png`, `*.jpg`) directly to `/home/agentops/` (`~`) or project roots.
- **Canonical Path**: `/home/agentops/screenshots/<project_or_feature>/`
- **Example**:
  ```python
  from pathlib import Path
  OUT = Path("/home/agentops/screenshots/khatmine")
  OUT.mkdir(parents=True, exist_ok=True)
  await page.screenshot(path=str(OUT / "01_landing.png"), full_page=True)
  ```

## 2. Scratch and Probe Scripts
- **Rule**: One-off diagnostic probes, shoot scripts, or curl wrappers MUST be placed in `/home/agentops/scratch/`.
- **Cleanup**: Delete scratch scripts once QA passes, or leave them isolated in `scratch/`. Never leave loose `.py`, `.sh`, or `.js` in `/home/agentops/`.

## 3. Delivery
- When sending media via Telegram, reference the absolute path under `/home/agentops/screenshots/`:
  `MEDIA:/home/agentops/screenshots/khatmine/01_landing.png`
