---
name: text-to-3d
description: "Use when generating or converting 3D models via cloud MCP."
version: 1.0.0
author: Ujang
license: MIT
platforms: [linux, macos, windows]
metadata:
  hermes:
    tags: [3D, text-to-3d, image-to-3d, tripo3d, mcp, procedural-generation, glb, assets]
    category: creative
    related_skills: [touchdesigner-mcp, comfyui]
---

# Text-to-3D Generation via Cloud MCP

Generate, refine, rig, texture, and convert 3D models from text prompts or reference images using cloud-based AI generation services (e.g., Tripo3D) through Model Context Protocol (MCP), completely headless without requiring local 3D software (Blender/Maya).

## Architecture & Transport

```
Hermes Agent (mcp client) -> stdio / npx -> tripo-ai-mcp-server -> Cloud Tripo API -> GLB / FBX Assets
```

- **Transport:** stdio via `npx -y tripo-ai-mcp-server`.
- **Runtime requirements:** Node.js v18+ and `npx` available in PATH.
- **Python requirement:** Python `mcp` SDK installed in the active Hermes virtual environment.
- **Storage/Compute:** Headless; all heavy mesh synthesis and neural radiance/diffusion compute runs in the cloud. Local host only receives and stores the final exported asset files (`.glb`, `.fbx`, `.obj`).

## Hermes MCP Registration

Register the MCP server in `~/.hermes/config.yaml` under the `mcp_servers` section:

```yaml
mcp_servers:
  tripo:
    command: "npx"
    args: ["-y", "tripo-ai-mcp-server"]
    env:
      TRIPO_API_KEY: "${TRIPO_API_KEY}"
    timeout: 300
    connect_timeout: 60
```

Alternatively, register via the Hermes CLI:

```bash
hermes mcp add tripo --command npx --args -y tripo-ai-mcp-server --env TRIPO_API_KEY="your_api_key_here"
```

Verify connection and tool discovery without consuming generation credits:

```bash
hermes mcp test tripo
```

## Available Toolset (tripo-ai-mcp-server)

1. `text_to_3d` — Generate a draft 3D mesh from a textual prompt.
2. `image_to_3d` — Generate a 3D mesh from a reference 2D image URL.
3. `multiview_to_3d` — Generate high-fidelity 3D mesh from multi-angle images.
4. `refine_model` — Enhance geometry and texture resolution of an existing draft model.
5. `animate_prerig_check` — Evaluate mesh topology and geometry suitability for skeleton rigging.
6. `animate_rig` — Automatically apply an animation skeleton to a humanoid/bipedal mesh.
7. `animate_retarget` — Retarget preset animations (walk, run, dance) onto rigged models.
8. `stylize_model` — Apply visual style presets (e.g., lego, voxel, clay) to the model.
9. `convert_model` — Convert output between formats: `GLB`, `FBX`, `OBJ`, `USDZ`, `STL`.
10. `get_task_status` — Query progress and download URLs using task ID (free / 0 credit cost).

## Standard Workflow

### Step 1: Health Check & Tool Discovery (Zero Credit Cost)
Verify server initialization and tool readiness before submitting prompts:
- Ensure `TRIPO_API_KEY` is present in the environment or config.
- Run `hermes mcp test tripo` or poll `get_task_status` with a dummy/test probe.
- Do NOT trigger generation tools during diagnostic checks.

### Step 2: Draft Generation
Submit prompt with desired geometry guidelines:
- Prompt design: Focus on primary subject, silhouette, and stylistic details (e.g., `"low-poly cyberpunk street lamp, game-ready"`).
- Capture the returned `task_id` immediately from the response.

### Step 3: Polling & Task Completion
3D generation runs asynchronously on remote GPU clusters (typically 15–90 seconds):
- Poll `get_task_status(task_id="...")` at intervals of 5–10 seconds.
- Monitor `status`: `queued` -> `running` -> `success` / `failed`.
- On `success`, extract the `output.model` URL.

### Step 4: Refinement, Rigging, or Conversion (Optional)
- For animation: run `animate_prerig_check`, then `animate_rig(original_model_task_id=...)`.
- For web/runtime engines: `GLB` is standard for Three.js / WebGL; `FBX` for Unity/Unreal; `USDZ` for iOS/macOS Quick Look.
- Use `convert_model` if a specific target format is needed.

### Step 5: Asset Download & Local Validation
Download the final model artifact to the designated project asset folder:
```bash
curl -fLo asset.glb "<output_model_url>"
```
Verify file integrity and size (`ls -lh asset.glb`).

## Pitfalls & Best Practices

1. **Do not install Blender for cloud generation:** Cloud MCP tools produce engine-ready assets without local DCC installation.
2. **Distinguish Environment Variable Names:** The upstream package expects `TRIPO_API_KEY` (some docs refer colloquially to `TRIPO_API_SECRET`).
3. **Credit Conservation:** Every generation call (`text_to_3d`, `image_to_3d`, `refine_model`) consumes API credits. Always verify task parameters and get user confirmation before kicking off generation runs.
4. **Never Log Secrets:** Keep API tokens masked in logs, chat transcripts, and error reports.
5. **Asynchronous Polling Required:** The initial call returns a job capability/task ID, not the 3D binary. Do not assume the model is ready immediately.
