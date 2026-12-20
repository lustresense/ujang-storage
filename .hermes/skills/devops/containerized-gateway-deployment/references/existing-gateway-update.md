# Updating an existing gateway without re-setup

## Scope and preflight
- Identify the actual host, service ExecStart, package path/version, and data-directory path. Do not infer Docker installation from the presence of Docker, or confuse a standalone gateway with an embedded router in another project.
- Preserve accounts, API keys, combos/routes, environment, launcher, and ingress. Owner's update request is not authorization to repeat onboarding or reset credentials.
- Record baseline service and HTTP status. An unauthenticated API returning 401 can be expected; compare against baseline, not a blanket requirement for 200.

## Execution and verification
1. Stage an exact old release package and a consistent SQLite online backup in a permission-restricted local rollback directory. Never print database values or read/copy unrelated token files. Merely copying a live SQLite file is not an online backup.
2. Install an explicit verified target version using the existing installation method and prefix. Check native dependencies with the runtime and module-resolution path actually used by the service.
3. Restart only the scoped gateway service. For user services on VM111 use XDG_RUNTIME_DIR=/run/user/$(id -u).
4. Independently verify installed version, running service, version endpoint, baseline HTTP/auth behavior, and DB integrity. Compare metadata counts without dumping credential values. No paid inference test unless authorized.
5. Verify rollback files exist. Explain rollback as precaution, not proof of a previous update failure. A healthy update does not by itself imply the archive should be deleted.

## Validated example and boundaries
A VM111 npm/systemd 9Router update from 0.5.109 to 0.5.111 used the existing npm prefix and service. Independent checks confirmed active/running, HTTP / and /api/version 200, unauthenticated /v1/models 401 both before and after, live and rollback SQLite integrity ok, and preserved counts for settings/provider connections/API keys/combos. This validates package/service/database checks, not paid upstream inference or every provider route. Re-discover paths and versions rather than treating those historical values as current.

## Image cleanup is a separate task
List images and all containers, including stopped containers. Restrict deletion to matching images proven unused and explicitly authorized. Do not use broad image/system prune. An npm rollback tarball and SQLite backup are not Docker images. If no gateway image exists, report that nothing was deleted; do not remove unrelated images to satisfy the wording.
