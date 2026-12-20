# Instant Liveness Triggers & Container Asset Synchronization

## 1. Eliminate Multi-Tier Gating Countdowns
- **The Pitfall**: Chaining a liveness event (such as a valid MediaPipe blink) into a secondary polling timer (e.g. `requiredFaceMs: 1400`, `remain: 2s`) causes severe user frustration. Users perceive this as lag, unresponsiveness, or a broken camera feed.
- **The Pattern**: The instant the liveness state machine completes (e.g. `onBlinkComplete` fires), immediately capture the required frames and dispatch the recognition payload to the backend. Do not introduce intermediate waiting states or countdowns.

## 2. Containerized Static Asset Synchronization
- **The Pitfall**: In Docker deployments where frontend assets (`static/`, `templates/`) are copied into the image (`COPY . /app`) without host bind mounts, editing files on the host filesystem does not update what the running container serves. Users reloading the page still see stale code and assume the fix failed.
- **The Pattern**:
  1. Sync files immediately into the running container:
     ```bash
     docker cp <host_path>/. <container_name>:/app/<target_path>/
     ```
  2. Reload or restart the application worker (e.g., `docker kill -s HUP <container_name>` for Gunicorn).
  3. Verify the live endpoint using `curl -fsS <url>` before declaring the change complete.
