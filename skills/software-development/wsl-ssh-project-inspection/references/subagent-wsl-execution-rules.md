# Subagent WSL Execution Rules & Headless Playwright Quirks

## 1. Remote File Mutation Barrier (VM vs WSL)
- **Local Tools Trap:** Hermes local file tools (`patch`, `write_file`, `read_file`, `search_files`) ONLY execute on the local VM filesystem (`/home/agentops/`).
- When a subagent is delegated to work on WSL (`/home/user_06/...`):
  - Any call to `patch` or `write_file` on a WSL path fails with `Failed to read file` or silently touches local paths.
  - Subagents MUST execute all file reads and mutations over SSH:
    - Edit via Python: `ssh ... 'python3 -c "with open(...): ..."'`
    - Overwrite/create via heredoc: `ssh ... 'cat << "EOF" > path ... EOF'`
  - Parent delegator MUST explicitly remind subagents: "Do not use local Hermes tools (patch, write_file) on WSL paths; use SSH commands."

## 2. Orchestrator Anti-Looping (Zero Serial SSH)
- The parent orchestrator must NOT run 20+ sequential SSH debugging or inspection commands.
- Repetitive test runs, E2E debugging, and code fixes must be delegated to leaf subagents. Parent handles triage, contracts, and integration.

## 3. Headless Browser E2E & React 18 / Next.js Event Routing
- In Playwright headless browser testing of Next.js/React 18 game apps:
  - Synthetic event handlers (`onPointerDown`, `onClick`) attached to React root will NOT trigger from `locator.dispatchEvent('pointerdown')` unless `{ bubbles: true }` is explicitly provided.
  - Native Playwright actions (`locator.hover()`, `page.mouse.down()`, `page.mouse.up()`) trigger full browser event pipelines reliably.
  - For continuous movement (e.g. holding arrow keys):
    Dispatching window keyboard events:
    ```js
    await page.evaluate(() => {
      window.dispatchEvent(new KeyboardEvent('keydown', { code: 'ArrowRight', bubbles: true }));
    });
    ```
    is more reliable than `page.keyboard.down()` if focus is lost from the canvas.

## 4. WSL Portproxy Deadlock Recovery (WSAETIMEDOUT)
- When WSL internal service hangs and portproxy 2222 times out during banner exchange:
  - Windows host SSH on port 22 (`pa-windows`) remains accessible.
  - Recovery from VM:
    1. Shutdown hung WSL: `ssh pa-windows 'wsl --shutdown'`
    2. Restart WSL SSH service: `ssh pa-windows 'wsl -u root -e /usr/sbin/service ssh start'`
    3. Reset known_hosts if ECDSA key rotated: `ssh-keygen -R "[10.252.173.211]:2222"`
