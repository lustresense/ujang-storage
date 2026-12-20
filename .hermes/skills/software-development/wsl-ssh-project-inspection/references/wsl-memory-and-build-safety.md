# WSL Memory & Build Safety Protocols (VM 111 <-> Windows <-> WSL)

## 1. Owner Project Vocabulary & Stacks
- **PA (Proyek Akhir)**: Skripsi PENS D4 TRM (Sketchbook Universe, MediaPipe gesture low-light, Node.js + Canvas / Web).
  - Stack: Node.js, WebGL/WASM MediaPipe, Vite/Next.
  - **CRITICAL**: PA does **NOT** use Cargo/Rust. Cargo/Rust was only used in LumaBar (desktop dock).
  - Do not confuse PA with "Personal Assistant" or invoke Cargo.

## 2. WSL2 RAM Limits & OOM Spike Prevention
- **Default WSL Behavior**: Takes 50% of Windows Host RAM (~7.7 GB on 16 GB host).
- **Spike Trigger**: Heavy parallel compilation (`cargo build` default jobs = CPU cores, or multiple concurrent `npm run build` / `vite build`).
- **Parallel Subagent Build Rule**:
  - Subagents dispatched via `delegate_task` are **STRICTLY FORBIDDEN** from running `npm run build`, `cargo build`, or starting dev servers.
  - Running parallel builds across multiple subagents causes instant OOM freeze (>8 GB consumption).
  - Use **1 shared watcher / dev server** in background (e.g. Next.js on port 5555 with HMR). Subagents only save files.
  - Only the orchestrator (Ujang) runs `npm run build` once as a single final verification gate after all workers complete.

## 3. SSH Connectivity & Recovery Channels
- **Primary Lane (Port 2222)**: VM 111 -> Windows LAN (`10.252.173.211:2222`) -> WSL OpenSSH (`user_06`).
- **Emergency Fallback (Port 22)**: Alias `pa-windows` -> Windows OpenSSH (`10.252.173.211:22`) -> Windows host (`user 06` in PowerShell).
- **Dynamic IP Reset**: When WSL restarts or Windows sleeps, internal WSL IP changes. If port 2222 drops, connect via `ssh pa-windows` to inspect `wsl.exe --status`, get new IP via `wsl.exe -d Ubuntu -u user_06 -- hostname -I`, and update Windows portproxy (`netsh interface portproxy`). Port 2222 drop does NOT mean WSL is destroyed.
