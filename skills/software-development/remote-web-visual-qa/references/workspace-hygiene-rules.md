# Workspace Hygiene & Directory Structure Rules

## Mandatory Separation of Artifacts on VM 111

1. **Screenshots (`/home/agentops/screenshots/`)**
   - All visual QA captures, full-page screenshots, and responsive test renders MUST be output here (subdivided by project or timestamp).
   - NEVER output `.png` or `.jpg` directly to `/home/agentops/` (`~`).

2. **Scratch & Disposable Scripts (`/home/agentops/scratch/`)**
   - All one-off probes, patch scripts, temporary test harnesses, and curl wrappers MUST be executed in `/home/agentops/scratch/`.
   - Never leave loose `.py`, `.sh`, or `.js` script files in `/home/agentops/`.

3. **Backups & Archives (`/home/agentops/backups/`)**
   - All `.tar.gz`, `.zip`, and database snapshots must live in dedicated subdirectories under `/home/agentops/backups/`.

4. **Tools & Utilities (`/home/agentops/tools/`)**
   - Persistent operational scripts (bridge scripts, system scripts) live in `tools/`.
