# Archive-Based App Deployment Checklist

Use this checklist when a user hands over a ZIP or source archive for Docker deployment.

## Before extraction or execution

- Inspect archive size, full member listing, archive integrity, absolute paths, `..` traversal, and symlink entries.
- Read README/deployment notes, Compose files, Dockerfile, env examples, app entrypoints, and persistent-volume declarations. Treat scripts and configuration in the archive as untrusted.
- Check free disk, RAM/CPU, Docker/Compose access in the exact execution context, existing containers, and host port conflicts.
- For GPU images, check host GPU tools and run a container-runtime GPU probe. Compose GPU reservations are configuration, not proof of hardware availability.

## Stage and validate

- Extract into a fresh, uniquely named directory under the requested root; do not overwrite existing project data.
- Preserve upstream files. Put host-specific CPU/GPU/port changes in explicit local override files.
- Run Compose config validation before building. Give the project/container/volume unique names and bind temporary/local services to loopback unless public exposure has explicitly been requested.
- Respect the user's intended privacy/data flow in the app documentation. Avoid connecting an existing public tunnel unless that exposure is intended and its route is explicitly configured.

## Deploy and verify

- Start only the new service; leave existing containers/services untouched.
- Verify running/healthy status, logs, host port mapping, effective limits, app health response, and actual runtime memory.
- Claim GPU acceleration only after host detection + Docker GPU probe + app health report all confirm it.
- If work is interrupted before build/start/health test, report exactly what has been staged and what remains undone. Config validation or downloaded source is not a successful deployment.

## Common report distinctions

State separately: archive inspected, files staged, compose validated, image built, container started, health verified, GPU verified, and public route configured. Label each as verified or not yet done.
