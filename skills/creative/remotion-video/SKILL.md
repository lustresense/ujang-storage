---
name: remotion-video
description: Use when creating React videos or teasers with Remotion.
version: 1.0.0
author: Ujang & Owner
license: MIT
metadata:
  hermes:
    tags: [video, remotion, react, animation, teaser, rendering, wsl]
---

# Remotion Video Production Pipeline

Use when creating programmatic videos, teasers, motion graphics, countdowns, and social reels using React, TypeScript, and Remotion. Governs project scaffolding, browser engine setup, visual proofing via still frames, and multi-core headless rendering on WSL or Linux.

## When to Use

- Programmatic generation of teaser videos, product announcements, and social media reels (9:16 vertical 1080x1920 or 16:9 horizontal 1920x1080).
- Animating complex SVGs, kinetic typography, spring physics, and particle systems with React components.
- Rendering headless MP4 videos on remote WSL/Linux host and delivering to chat platforms (Telegram, Discord) via native attachments.

## Core Stack & Dependencies

| Tool | Role | Notes |
|---|---|---|
| `remotion` | Core animation engine | `useCurrentFrame()`, `interpolate()`, `spring()` |
| `@remotion/cli` | Headless rendering CLI | Invoked via `npx -p @remotion/cli remotion` |
| Chrome Headless Shell | Headless renderer | Managed via `remotion browser ensure` |
| FFmpeg | Video encoding / muxing | Used internally by Remotion |

---

## Non-Negotiable Workflow

### 1. Environment & Scaffolding
Ensure Node.js and npm are available in `PATH` (on remote SSH, explicitly prepend NVM path if needed):
```bash
export PATH="/home/user_06/.nvm/versions/node/v22.23.4/bin:/home/user_06/.local/bin:$PATH"
mkdir -p <project-dir> && cd <project-dir>
npm init -y
npm install remotion @remotion/cli react react-dom
```

Ensure the headless browser binary is downloaded:
```bash
npx -p @remotion/cli remotion browser ensure
```

### 2. Project Layout
```
<project-dir>/
├── package.json
├── src/
│   ├── index.ts           # registerRoot(Root)
│   ├── Root.tsx           # <Composition id="..." component={...} durationInFrames={450} fps={30} width={1080} height={1920} />
│   └── VideoComponent.tsx # Pure deterministic React animation
└── out/
    ├── frame-350.png      # Still frame proof
    └── teaser.mp4         # Final rendered video
```

### 3. Proofing First with Still Frames
**Never render the full video blindly.** Always render a still frame at the visual climax or key reveal (e.g. frame 300-350):
```bash
npx -p @remotion/cli remotion still src/index.ts <CompositionId> out/frame-350.png --frame=350
```
- Copy the frame to VM cache (`~/.hermes/cache/<topic>/audit/`).
- Inspect using `vision_analyze` to check typography, alignment, contrast, color harmony, and logo proportions before proceeding.

### 4. High-Performance Multi-Core Rendering
Leverage multi-core CPUs by setting concurrency (e.g. `--concurrency=8` or `--concurrency=12` on 16+ core machines):
```bash
npx -p @remotion/cli remotion render src/index.ts <CompositionId> out/teaser.mp4 --concurrency=8
```
For a 15-second 1080x1920 30fps clip (450 frames), 8x concurrency finishes rendering in ~20 seconds.

### 5. Media Delivery & Workspace Hygiene
- Copy output video from WSL to VM cache:
  ```bash
  mkdir -p /home/agentops/.hermes/cache/<topic>
  scp -P 2222 user@host:<project-dir>/out/teaser.mp4 /home/agentops/.hermes/cache/<topic>/teaser.mp4
  ```
- Send to Telegram chat natively using:
  `MEDIA:/home/agentops/.hermes/cache/<topic>/teaser.mp4`
- Never write media or temporary scripts directly to `$HOME` (`/home/agentops`).

---

## Critical Implementation Rules

1. **Deterministic Frames Only:**
   Every frame must be a pure function of `frame = useCurrentFrame()`. Never use unseeded `Math.random()`, `Date.now()`, or external mutable state inside the render tree. Use deterministic hash or index-based formulas for particle generation.

2. **Spring Physics & Clamping:**
   Always clamp interpolations unless deliberate overshoot is desired:
   ```typescript
   const opacity = interpolate(frame, [0, 20, 80, 100], [0, 1, 1, 0], {
     extrapolateLeft: "clamp",
     extrapolateRight: "clamp",
   });
   ```

3. **`npx` Executable Resolution Pitfall:**
   Running `npx --yes remotion` or `npx --yes @remotion/cli` often triggers `npm error could not determine executable to run`.
   **Fix:** Always specify package flag explicitly: `npx -p @remotion/cli remotion <command>`.

4. **Zero-Spill Principle for Teasers:**
   When creating teasers for unreleased products, focus on mood, rhythm, typography, philosophical hook, and domain reveal. Do not render screenshots or leak private core UI features unless explicitly instructed by Owner.
