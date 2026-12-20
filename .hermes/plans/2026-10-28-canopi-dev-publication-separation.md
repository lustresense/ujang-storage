# canoPi Dev / Publication Separation Implementation Plan

> **For Hermes:** Implement approved tasks with native delegate_task and independent verification. Planning only; no repository creation, export, implementation, commit, push, visibility change, or release is authorized by this document.

**Goal:** Preserve one authoritative development source while producing a curated, reproducible public-source repository with professional user documentation and a developer-facing RELEASE.md publication map.

**Architecture:** Keep the current WSL Git checkout authoritative. A proposed ignored `publish/canopi/` subdirectory contains an independently versioned publication checkout, populated only by a reviewed allowlisted exporter from a named dev commit. It is not a second manual development tree. Existing `release/` remains generated installer/build output, distinct from the source publication checkout.

**Tech Stack:** Existing Tauri/Rust, React/Vite/Node, PowerShell build scripts; proposed Node exporter using standard library and node:test. Native Git per host; no new service.

## Verified context and limits

- WSL root: `/home/user_06/projects/canoPi-desktop-source-v0.3/canopi-release-build-8fa721e`.
- Access: VM via SSH `pa-windows` then `wsl.exe -d Ubuntu -u user_06`; source edits and builds run in WSL/Windows, never a VM shadow source checkout.
- Active clean branch observed: `checkpoint/pre-wireframe-20261028`, HEAD `f2353de1fcf67f43f0489fb28fb2f3835c83c67c`.
- Current remote: public `https://github.com/lustresense/canopi.git`. Current dev/master remain untouched. Existing public history is not made private or erased by creating a clean repository.
- Current `.gitignore` ignores `release/`, `dist/`, `node_modules/`, `src-tauri/target/`, upstream checkouts, generated provenance, engine binaries and injected upstream license files. It does NOT yet ignore proposed `publish/`.
- `BUILD-WINDOWS.cmd` calls `scripts/build-windows.ps1`, produces installer/source ZIP/SHA256SUMS/manifest/report under `release/`. Full dependency closure must be tested before narrowing public scripts/docs.
- Version remains internal `0.0.1`; no beta, release tag or stable claim. Existing OAuth/status, Rust derive import, Cloud Light and native router gaps remain unresolved. Source snapshot publication and installable release are different gates.

## Proposed layout

```text
<existing-dev-root>/                 # authoritative development repository
├── .git/                           # existing remote/history
├── src/
├── src-tauri/
├── tests/
├── scripts/
│   └── export-public-source.mjs     # proposed allowlisted exporter
├── config/
│   └── publication-manifest.json   # source/destination mappings and policies
├── docs/                           # research/internal planning retained here
├── .hermes/plans/
├── RELEASE.md                      # publication map, procedure, last verified push
├── CHANGELOG.md                     # development history; no duplicate source state
├── release/                        # ignored generated binary artifacts, already exists
└── publish/                        # proposed parent ignore; never stage in dev repo
    └── canopi/                     # independent publication checkout
        ├── .git/                   # DIFFERENT approved remote; not git submodule
        ├── README.md               # user-facing, no readiness exaggeration
        ├── LICENSE
        ├── THIRD_PARTY_NOTICES.md   # verified attribution, not invented ownership
        ├── CHANGELOG.md            # curated actual public changes, starts 0.0.1
        ├── SOURCE-MANIFEST.json    # dev SHA + exported path hashes + target version
        ├── .gitignore
        ├── .github/workflows/      # only reviewed portable workflows
        ├── src/
        ├── src-tauri/              # source/config/icons/capabilities/windows resources
        ├── tests/                  # tests needed to verify supported distribution
        ├── scripts/                # complete reproducible build dependency closure
        ├── patches/omp/            # required engine patch series
        ├── package.json
        ├── package-lock.json
        ├── vite.config.js
        ├── index.html
        ├── BUILD-WINDOWS.cmd
        ├── assets/                 # reviewed necessary branding/screenshots
        └── docs/
            ├── INSTALL.md
            ├── BUILD.md
            ├── CONFIGURATION.md
            ├── TROUBLESHOOTING.md
            └── KNOWN_LIMITATIONS.md
```

Professional docs originate from reviewed dev-side templates, proposed `docs/public/`, then map into publication root/docs. Required build inputs outside listed paths must be included explicitly after dependency inspection. No blanket `src-tauri/**` copy: exclude targets, generated files, engine EXEs and local profiles.

## Task 1: Freeze destinations and authority before mutations

**Objective:** Resolve repository ownership/name/visibility explicitly before creating or pushing any target.

- Proposed role split: current checkout/remote remains development and checkpoint history; separate clean public repository name TBD Owner approval.
- Alternative if Owner wants `lustresense/canopi` to remain the polished public product: agree a dev remote relocation/rename and preserve the existing history first. Do NOT rename/change visibility/rewrite current remote implicitly.
- Do not init a nested repo until scope approved, `publish/` ignored, and both roots/remotes have been verified.
- No forced history squash, automatic deletion or copying secrets to a new Git history.

**Validation:** written explicit dev/public remote mapping; parent `git ls-files publish` is empty; no nested gitlink. Local parent and nested Git roots/identities unambiguous.

## Task 2: Define publication contract (docs/config only)

**Files proposed:** `.gitignore`, `RELEASE.md`, `config/publication-manifest.json`, `docs/public/{README,INSTALL,BUILD,CONFIGURATION,TROUBLESHOOTING,KNOWN_LIMITATIONS,CHANGELOG,THIRD_PARTY_NOTICES}.md`.

`RELEASE.md` must contain:
1. Exact dev/public local roots and remotes, roles, active publication branch.
2. Proposed public tree and path mapping table: source -> target -> reason.
3. Inclusion list and forbidden paths.
4. Separate source export, source push, binary build, public Release gates.
5. Explicit version ownership: `0.0.1` until Owner authorizes bump.
6. Exact validation commands/evidence, known gaps; no fake readiness.
7. Last verified publication record: dev SHA, public SHA/branch/URL, exported manifest hash, verification date. Overwrite current summary; real change history stays CHANGELOG/Git.
8. Recovery: regenerate from named dev SHA or revert public commit through normal reviewed Git; never reset/force-push defaults.

Public README: what app does, accurate supported capabilities/status, real screenshots with capture context, actual supported platform, installation only if a verified artifact exists, setup/auth limits, usage, links to build/troubleshooting, license/attribution. Do not copy internal research logs, personal usernames/host paths or unverified performance marketing.

## Task 3: Implement safe exporter after approval (TDD)

**Create:** `scripts/export-public-source.mjs`, `tests/publication-export.test.mjs`.

1. RED: tests for allowlist-only output, excluded `.git/.env*/credentials/session/logs/node_modules/dist/target/release/publish/.hermes` trees, symlink/path traversal refusal, dirty-source refusal, unknown destination files, preservation of destination `.git`, deterministic manifest and idempotency.
2. Run `node --test tests/publication-export.test.mjs`; confirm a real failure before implementation.
3. Implement dry-run default. Source must be a named clean committed snapshot; export bytes from that snapshot, not mutable worktree. No submodule/upstream checkout traversal. A fixture subdir may be safe test data but never include auth/session data.
4. Destination writes only to approved publication root; `.git` untouched. New checkout/initialization is a separate explicit step, not an export side effect.
5. Unknown destination files stop apply with a report. No rsync --delete, git clean/reset or wholesale directory replacement. Obsolete managed paths are reported; removal requires reviewed explicit scope.
6. Apply must show add/change/remove candidates before publishing; never auto-commit/push. Preserve existing source line endings and executable mode when required.
7. GREEN: run tests; repeated export from same SHA produces identical content hashes and no new changes.

**Proposed CLI contract, NOT implemented:** `node scripts/export-public-source.mjs --source <dev-sha> --dest publish/canopi --dry-run` then approved `--apply`.

## Task 4: Validate clean publication source

- Inspect full export tree/staged diff; scan allowlisted content for credential patterns without printing values. Secret scan is not a guarantee of absence.
- Clean checkout test with disposable dependencies in isolated validation directory; do not pollute source or reuse hidden local engine/config dependencies.
- `node --test src/runtime/*.test.mjs tests/*.test.mjs`; `node node_modules/vite/bin/vite.js build`.
- Windows Rust check/build/test and engine build/provenance through existing build chain; review script dependencies before selecting a public subset. A missing build input blocks reproducibility.
- User/platform acceptance for ready-release claim: login -> select model -> prompt -> stream -> tools/worker -> Kanban -> reopen -> clean exit, plus installer/uninstaller retention. Do not call paid provider routes or deploy without permission.
- Current native gaps mean a development source snapshot can be labeled incomplete, but no installable stable release claim.

## Task 5: Publish only reviewed artifact class after authorization

- Checkpoint current dev before implementation; implementation on new task branch, never edit recovery checkpoint.
- First publish is explicit repo creation/target decision; do not infer from request for plan.
- Normal non-force commit/push to approved public branch; no automatic tag/release or CI dispatch. Review workflow triggers/cost before enabling.
- Source Git repo contains reproducible source + professional docs; installer/source ZIP/checksums/provenance/build report belong to GitHub Releases only after version/release approval, not committed large binaries.
- Verify remote public SHA and tree/manifest. Then record public/dev SHAs in dev `RELEASE.md`; commit/update dev documentation separately. Avoid circular embedding of the public commit SHA inside its own commit.
- Update project NOW in place and INDEX only for locator/authority changes; CHANGELOG under Unreleased. Distinguish all future reports as dev push vs public-source push vs binary Release.

## Risks and trade-offs

- Two repos add publication bookkeeping; one repo plus development branches is simpler. Separate repo is justified by the requested curated public tree, not a security guarantee.
- Nested checkout risk: ignored parent directory, explicit `git -C` for every operation, no `git add .` or submodule registration.
- Existing public dev history remains public; private-dev migration/visibility changes need explicit Owner decision.
- Allowlist drift can break build or omit license notices; clean-source build and attribution gate required.
- A professional README must not imply unfinished features work. No release promotion based on docs polish or passing static tests.

## Acceptance

- One authoritative source, no manual edits to generated public source.
- `RELEASE.md` makes every push destination and tree reproducible.
- Public export contains required build/test/patch/license inputs, no internal caches/history/secrets.
- Dev checkpoint preserved; parent Git does not track nested checkout.
- No implementation/publication until Owner approves plan and target mapping.

## Status

PLAN ONLY. Existing repo read-only inspected; this plan markdown is the only project file created by this turn. No release repo/folder or exporter created; no commit/push/deploy/version change.
