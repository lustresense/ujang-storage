# Sketchbook React–KAPLAY Integration Plan

**Status: PROPOSED, READ-ONLY AUDIT COMPLETE. Await Owner review before gameplay mutation.**
**Goal:** Connect accepted React world artwork to the application's existing KAPLAY gameplay, not a new engine, not a sandbox import.
**Architecture:** React owns fixed scenery and decorative atmosphere; existing KAPLAY owns simulation, input consequences and foreground moving entities. One explicit coordinate contract joins both layers.
**Tech stack:** Next.js/React/TypeScript, installed KAPLAY 3001.0.0, existing Vitest/Playwright. No new dependency recommended.

## 1. Secured baseline and audit scope

- WSL worktree `/home/user_06/sandboxes/sketchbook-react-visual-first`, branch `visual/react-stage-preview`.
- Local cleanup commit `c2f7c23faadbd03f95e53c432910242cbb205234`; parent `ddda89b343f329c8a85d64745755ae627be148ad`. Ten relevant cleanup/test/evidence/changelog files committed. No push, merge or deployment.
- Tracked tree clean after commit. Existing QA logs, server helper and node_modules remain untracked and excluded, not deleted.
- Canonical checkout `/home/user_06/projects/sketchbook-universe`: clean `level1-playable`, HEAD `2929a65a657d4c6c9e01b83b8f51bc401f149716`.
- Artwork, atmosphere, metadata and existing gameplay unchanged by cleanup. Parent reran typecheck and 10 visual tests successfully; previous cleanup full run 142/142, build/lint and browser capture are recorded separately. No integrated gameplay test was executed during this audit.
- Two independent READ-ONLY auditors: runtime/controller/coordinates and placement/HITL/spec. Parent read cited implementation and relevant author PRD and checked final Git state. No gameplay mutation.
- Source paths below relative to `implementation/`, unless prefixed `../`. Citations valid at cleanup commit; gameplay identical to parent.

## 2. Authority and actual dependencies

Read current user requirements, root INSTRUCTION.md, CHANGELOG active/unlocked sections, SOURCE_OF_TRUTH.md and WORKING_CONTEXT.md. Root SPEC.md is a template. Root PRD.md and historical WORKING_CONTEXT do not describe the current runtime reliably.

Relevant gameplay intent: `../.ops/inbox/rnd/PRD_SKETCHBOOK_UNIVERSE_v1.0.md:326-392,695-703`: resolved human decision, contextual Solid/Danger/unresolved, recovery, progressive AI-literacy experience. Exact obstacles/object lists/control details are not silently finalized by that document. Owner's newly accepted visual baseline is authoritative for appearance, not automatic authorization of new mechanics.

Actual dependency graph:

```text
DrawingInput -> PredictionProvider -> DecisionPanel (explicit decision commit)
  -> FlowController: HumanDecision.finalLabel -> resolveBehavior(level)
  -> falling -> placing -> gameplay -> recovery/completion

SketchbookApp -> GameStage -> GameController -> createKaplayGame
GameStage input aggregation -> controller.setInput
GameStage pointer/hand cursor -> screenToWorld -> setPlacement/commitPlacementAt
KAPLAY callbacks -> GameStage/local outcome -> existing FlowController callbacks

StagePreview -> StageWorld -> StageArtwork -> StageAtmosphere
(preview controls/ribbon/caption are siblings outside StageWorld)
```

Evidence:
- `src/app/SketchbookApp.tsx:315-328`: active gameplay mount/callbacks.
- `src/app/state-machine.ts:202-250,272-309`: decisions, phase transitions, cycles.
- `src/components/game/GameStage.tsx:36-62,89-116,149-161,264-274`: input, lifecycle, placement, result handling.
- `src/game/game-controller.ts:3-14`: sole runtime import and generation guard.
- `src/game/kaplay-runtime.ts:15-95`: real active simulation and renderer.
- `src/components/stage-preview/StageWorld.tsx:1-21`: visual-only wrapper.

Do NOT revive `GameplayRuntime`, renderer.ts, physics.ts, behavior-spawner.ts or entities/level-props.ts as a second engine. They are not called by the mounted KAPLAY path. Legacy GameplayRuntime even treats unresolved differently. Historical FRONTEND_HANDOFF.md references world-simulation.ts/canvas-runtime.ts, which are absent; its fallback claims are not current implementation evidence.

## 3. Reuse / adapt / missing

### Reuse unchanged where possible
- HITL Accept/Correct/Override, finalLabel and behavior resolvers, prediction interface and DrawingInput.
- FlowController and existing phase/cycle ownership. Two explicit commits remain: decision, then placement confirmation.
- GameController lifecycle, KAPLAY player body/input/gravity/jump/collision API, existing decided-object falling/placing/commit/retry/reposition semantics.
- Keyboard/pointer controls and camera-driver interface; no MediaPipe/model/backend rewrite.
- StageWorld paper/16:9/atmosphere and original SVG paths/colors/animations. Preview remains isolated and defaults remain pixel-compatible.

### Narrow adapters required
- Per-level scene binding (level 1->scene 1; level 2->scene 2; level 3->scene 3). Scene 0 overview remains presentation, not a fourth playable level.
- Shared render/physics/pointer coordinate contract; stage geometry data distinct from academic/behavior level definitions.
- Configurable KAPLAY environment geometry/spawn/goal/hazards and viewport profile, with old defaults retained.
- Foreground render policy: transparent KAPLAY canvas; no KAPLAY background grid, ground graphics or flag graphics in integrated mode; retain invisible collision entities.
- Explicit gameplay actor mode in StageArtwork/StageWorld; eliminate static preview actor only in integrated mode. Preserve default previews and tests.
- Shared decided-object dimensions replacing existing +20/+24 mismatch.
- Scoped integration surface CSS, not another global fullscreen override.

### Not available in active implementation
- Platform array, spawnY, goalY, static hazard array, ladder mechanics or height-aware goal policy.
- Multiple persistent placed objects/stacking. Level 2 cycles reset input/world, not accumulated construction.
- Active moving eraser, fog visibility mechanic, or illustration-derived hazard registration.
- Typed per-frame actor snapshot/subscription. Rounded canvas dataset is telemetry, not a render API.
- Proof of actual KAPLAY alignment, target-device WebGL performance or physical camera acceptance. Existing mocked controller/spawner tests cannot prove these.

These are gaps, NOT an authorization to invent them. Preserve all behavior mappings and cycle counts unless separately reviewed.

## 4. Coordinate contract (recommended, not implemented)

Reject a naive overlay: current physics uses 800x380 with contain scaling, while level SVG uses 490x325 with `xMidYMid slice` inside 16:9. An affine map aligns coordinates; it cannot turn old flat banks into illustrated towers.

Recommended integrated profile: fixed physics viewport 800x450 (16:9), original source coordinates 490x325. Legacy mode retains 800x380. Do not resize/stretch SVG or rewrite its viewBox.

For source `(x,y)`, source box `(Sw,Sh)`, physics `(Pw,Ph)`:

```text
s = max(Pw/Sw, Ph/Sh)                  // SVG slice, not contain
ox = (Pw - Sw*s)/2; oy = (Ph - Sh*s)/2
physics = (ox + s*x, oy + s*y)
source = ((physics.x-ox)/s, (physics.y-oy)/s)

For a CSS world surface Cw x Ch (16:9):
t = Cw/Pw = Ch/Ph
client = surfaceRect.origin + t*physics
physics = (client-surfaceRect.origin)/t
```

For levels: `s=800/490=1.632653...`, `ox=0`, `oy=-40.306122...`. Cropping is exactly existing approved 16:9 slice. Example Level 1 source bank tops y196/y192 map to physics y279.694/y273.163. KAPLAY camera becomes centered on profile, not hardcoded (400,190).

Use one module for forward/inverse transforms, dimensions, debug collider projection and pointer/hand placement. Apply CSS pixels first; DPR affects backing store only, never gameplay coordinates. Reject input in letterbox margins, do not clamp it into a valid placement. Hand cursor must use the same local surface rectangle and inverse mapping as pointer.

Proposed contract in new `src/game/stage-geometry.ts` / `stage-transform.ts`:
- levelId, sceneIndex, sourceViewBox, physicsViewport, actor foot anchor/scale, platform surfaces, goal trigger, kill bounds, optional explicitly approved hazard regions, decidedObject dimensions.
- Geometry initially authored/measured in SVG coordinates; mapped once to physics. SVG artwork itself is not a collider parser.
- Decorative shadows, fold edges, atmosphere, rough filters and grass strokes do not automatically become collision bodies.
- Collider footprints and support edges require overlay review, especially irregular banks/roofs. Do not infer all collider surfaces from broad SVG bounding boxes.
- Placement legality/current outcomes consume the profile rather than hardcoded 800/380/460 or goalX alone. Old profile unchanged for old routes until intentional opt-in.

## 5. Stickman, flag and layer ownership

Recommended render stack:
1. React StageWorld base SVG scenery, source atmosphere ordering preserved.
2. Transparent KAPLAY foreground: player artwork attached to player body plus one decided object/drawing.
3. Existing necessary input/recovery UI outside the world; never slideshow/debug/ribbon controls as permanent gameplay HUD.

Exactly one player:
- Current SVG `<use data-asset-role="character-preview">` appears in every scene (`StageArtwork.tsx:80,103,131,152`); current KAPLAY body has its own procedural child stickman (`kaplay-runtime.ts:54-59`). Naive composition duplicates them.
- Add explicit actor policy with default `preview`; in gameplay omit only the static character instance, retaining original shared artwork definition. Do not hide the full player body using opacity hacks.
- Reuse the exact shared Stickman vector as the visual skin of the existing KAPLAY body. Preferred self-contained SVG asset loaded once to KAPLAY at sufficient backing resolution/linear filtering; do not rasterize the whole world. Preserve strokes/colors and source scale, avoid hand-redrawing the character. Verify browser SVG texture decode and clarity before accepting this method.
- Attach at a documented foot anchor: for top-left player body `(px,py,w,h)`, foot anchor `(px+w/2,py+h)`. Source symbol is foot-origin; renderer uses transformed source scene scale. No DOM dataset polling and no per-frame React state loop.
- Body dimensions are currently 24x40; source actor appearance differs materially. Keep appearance fixed; propose an explicit hull/foot contract and test overlap/clearance before changing body dimensions. Any hull/physics adjustment is a reviewed integration change, not cosmetic tuning hidden in a skin swap.
- If sprite quality fails, do not silently accept blur or add a second engine: revisit a typed frame snapshot/SVG actor slot in review. That option is more lifecycle work, not the initial parallel workstream.

Exactly one goal visual:
- Keep original SVG flag as sole flag artwork.
- Suppress only KAPLAY pole/banner graphics; register invisible trigger at that flag's reviewed anchor/standing platform.
- Remove/adapt integrated-mode `x>=goalX && grounded` shortcut; otherwise crossing a horizontal threshold at the wrong tower height can win. Legacy mode retains old behavior until isolated regression passed.

Fog ordering: existing fog/mist sit behind terrain. Do not move fog over the player or create obscuration rules. If later foreground occlusion is explicitly required, use separate reviewed masks/layers, not a silent z-order redesign.

## 6. Levels: implementation order and stop gates

### Level 1 — first complete vertical integration
- Bind scene 1 (Halaman yang Sobek). Measure bank boundaries around x154/358, y196/192; character source (42,198), flag (458,192). These are anchors, NOT final collision rectangles.
- Implement reviewed geometry/profile + skin + environment renderer adapter on isolated integration surface first.
- Reuse one-object bridge consequence, two explicit commits and input-driven movement. Confirm feet/bank contact, object top, gap width and goal trigger visually with collider overlay.
- Pass Solid traverse, Danger collision/fall recovery, unresolved non-support, idle-no-win, retry/reposition one-object preservation and all HITL branches.
- Only after Gate L1 pass consider switching actual /level1 mount through the same existing GameStage; preview does not become a separate gameplay engine.

### Level 2 — only after Level 1 adapter stable
- Bind scene 2 (Menara Lipatan). Requires actual multiple platform/goal-height data; old two-flat-bank geometry must not remain underneath a tower illustration.
- Existing config: 2 cycles; papan/balok Solid, duri Danger, tangga unresolved. Preserve this mapping/cycle semantics; do not infer ladder behavior from a label or drawing.
- Determine walkable caps/roof/steps from approved artwork and review collision overlay. Foot y190 to next cap y130 is 60 source units (~97.96 physics units under proposed map).
- Analytic warning only: current vJump=520, gravity=1600 gives max ideal rise84.5 physics (~51.76 source); this does NOT prove live traversal, but shows direct ascent cannot be assumed. Run actual KAPLAY reachability with current jump and one decided object; do not silently tune gravity/jump or add platforms.
- STOP if completing depicted route requires stacking, a ladder, persistent objects, higher jump or new support geometry. Request explicit mechanic/geometry decision rather than implementing a replacement game. Stacking/persistence remain out of current integration scope.

### Level 3 — after L2 decision/gate
- Bind scene 3 (Lorong Kabut Penghapus). Source banks y198/y160, left edge~130/right~362, flag (436,160), decorative spike region x130,y278,w238,h47 and intermediate art.
- Existing context: tali Danger, papan/tangga Solid, ember unresolved, 1 cycle. Preserve these.
- Review which depicted surfaces are supports and whether visible spike floor should be an active static hazard. No automatic conversion of art into mechanics; record proposed collider/hazard overlays for approval first.
- Reuse decided-object Danger/hazard collision; static floor hazards need narrow registration adapter, not new fail engine. No moving eraser/fog gameplay invented.
- Gate safe traversal, wrong-height no-win, visible-hazard contact, gap fail, recover/reposition, unchanged atmosphere and input controls.

## 7. Dependency graph, exclusive ownership and integration gates

Future only; no implementer currently dispatched. All workers use explicit SSH to the WSL task worktree, never VM shadow checkout. Start from recorded SHA and clean status. No concurrent checkout/commit/index writes by workers.

```text
G0 Owner reviews this plan + collider/mechanic policy
  -> A shared geometry/coordinate/actor contracts + failing tests
  -> G1 contract review/freeze
      -> B visual actor policy/asset export (exclusive visual files)
      -> C KAPLAY runtime/geometry integration (exclusive runtime files)
      -> D independent QA harness/tests (exclusive new test files)
  -> G2 artifacts returned + parent diff/contracts review
  -> E GameStage/controller/CSS assembly (single integration owner)
  -> G3 Level 1 live acceptance
  -> G4 Level 2 geometry/playability review + acceptance
  -> G5 Level 3 geometry/hazard review + acceptance
  -> Owner review; deployment remains separate authorization
```

Ownership by phase (paths relative implementation):
- A geometry owner: NEW `src/game/stage-geometry.ts`, `src/game/stage-transform.ts`, `tests/game/stage-transform.test.ts`, `tests/game/stage-geometry.test.ts`. During A only, owns any required `src/game/world-viewport.ts` profile extension and its tests. No domain behavior changes.
- B visual owner AFTER G1: `src/components/stage-preview/StageArtwork.tsx`, `StageWorld.tsx`, `stage-world.module.css`, new `src/game/assets/stickman-svg.ts`, existing `tests/components/stage-artwork.test.tsx`, `stage-world.test.tsx`. Default preview unchanged; shared symbol has one source, no copied paths that can drift. No runtime edits.
- C runtime owner AFTER G1: `src/game/kaplay-runtime.ts`, `placement-rules.ts`, existing `tests/game/placement-rules.test.ts`, `placement-xy.test.ts`. Consumes frozen A/B contracts. No GameStage or visual CSS edits. If asset is not yet available, implement against agreed API without committing fabricated stubs; integration validation waits for B.
- D QA owner AFTER G1: NEW `tests/game/stage-integration-contract.test.ts`, NEW `e2e/stage-integration.mjs` and dedicated evidence; no application source edits, no server/port killing, no existing e2e/run.mjs rewrite. Final tests run after E, never label mocks as actual physics evidence.
- E single integrator AFTER B/C returned: `src/components/game/GameStage.tsx`, `src/game/game-controller.ts`, NEW `src/components/game/game-stage.module.css`, NEW isolated `app/preview/integration/[scene]/page.tsx`, `tests/components/gamestage-controls.test.tsx`. Shared files from A/B/C may be edited only AFTER prior owner relinquishes and parent explicitly transfers ownership. No simultaneous authors.
- Parent only: git index/commits, integration gates, implementation CHANGELOG, NOW/INDEX and decisions. QA reviewer read-only after assembled diff.
- Frozen by default: state-machine.ts, behavior/decision resolvers, prediction/MediaPipe/backend and academic master decisions. `domain/levels.ts` can retain behavior data; new illustrated geometry uses keyed adapter, not silent behavior-map replacement.

Each mutation stage: narrowly scoped RED test -> minimal implementation -> GREEN -> diff review -> actual relevant browser gate. Do not spend worker budget re-auditing unchanged source. Failure reassigns only affected owner after ownership transfer. No two mutators on one file/stylesheet.

## 8. Regression gates (must be real execution, not claims)

G0/G1:
- Owner reviews 800x450 profile, collision/support/goal policy and actor hull approach. Record proposed geometry separately from accepted artwork.
- Unit transform round-trip <=1e-6 physics units. Desktop1920x1080,1366x768; portrait390x844; CSS letterbox; DPR1/2. Pointer/hand same local point yields same physics point. One source of object dimensions.

Visual/actor:
- Four default clean previews unchanged against c2f7c23 screenshots. SVG paths/colors/defs/atmosphere remain intact; preview SSR/ID/reduced-motion tests pass.
- Integrated route one engine, one foreground canvas, one visible controlled Stickman, one goal visual, one decided object. Render layers transparent in actual browser; feet/support alignment within2 CSS px at named anchors across sizes. Body silhouette/clearance checked, not only feet.
- Video demonstrates actual player movement and existing cloud/fog motion. No counter/ribbon/slideshow/debug text in student world. Debug collision overlay is opt-in isolated development tooling only.

Flow/gameplay:
- Test Accept rank1, Correct rank2 and rank3, Override, unresolved fallback, error/redraw. Nothing spawns as support before final decision plus placement commit.
- Falling->placing->explicit commit->input-driven gameplay. Idle never auto-wins. No rank1 bypass, no unresolved solid support.
- Both commits once; right-edge placement parity (+20/+24 issue addressed in adapter), invalid placement preserved without clamping into success.
- Actual KAPLAY collisions for banks/platforms/object/goal/hazards; no success below/above goal platform. Test jump/landing/offworld fail using runtime, not only pure functions.
- Retry preserves one object; reposition removes/reinstates collider; redraw resets; 2-cycle Level2 does not accidentally accumulate objects. Outcome/cycle/event callbacks exactly once per existing semantics.
- Preserve existing fail-local retry/result reporting semantics. Audit found GameStage forwards success to FlowController on summary, while local fail retry does not emit gameplay_result. Do not silently change analytics while integrating visuals; report separately.
- Blur/pointercancel/lost capture/hand loss/phase change neutralize input. Camera driver currently jump=false (`src/input/gameplay-gesture.ts:86-94`); keyboard/pointer jump exists. Do not claim NUI Level2 traversal or add jump gesture without separate review.

Lifecycle:
- Mount/unmount/rapid route change, React StrictMode, retry/redraw and controller generation guard: no leaked loops/listeners, stale active singleton, duplicate cameras or callbacks. DPR resize preserves alignment.
- Actual target browser GPU acceptance; Safari/iPhone and physical MediaPipe remain separate manual checks unless genuinely exercised.

Commands after future implementation, WSL implementation directory:
- `npm run typecheck -- --incremental false`
- `npm test`
- `npm run lint`
- `npm run build`
- New non-destructive `e2e/stage-integration.mjs` against only task-owned loopback server, with actual KAPLAY assertions and video/evidence. Do NOT run stale old E2E assumptions or its port-kill behavior.
- Smoke existing routes; only claim full gameplay E2E when full decisions/placement/movement/results were exercised.

Server QA caveat learned in cleanup: static-export build replaces `out`; server with cwd inside deleted output must be restarted using verified task-owned PID, not fuser-k/port wildcard kills. No user service, Cloudflare, firewall or production changes.

## 9. Main risks / stop conditions

1. Visual layer and old physics can disagree while each renders correctly; collider overlay + actual traversal is mandatory.
2. slice vs contain and global canvas 100vw/100vh!important (`app/globals.css:78-107`) can desync render/input. Scoped stage layout must win deliberately without changing other screens.
3. Duplicate actor/goal/ground or opaque KAPLAY background. Single-owner render policy mandatory.
4. Actor art/collision hull differs; do not hide this behind automatic scaling/tuning.
5. L2 elevated route may require unavailable mechanics; no silent stacking or jump tuning. L3 hazard intent likewise needs approval.
6. Tests currently mock controller and legacy spawner; passing them is insufficient live-physics evidence.
7. Camera cannot jump today; fallback control proof is not NUI proof.
8. Goal horizontal shortcut can falsely complete elevated maps; height-aware trigger necessary only for new integrated profile.
9. Legacy docs misstate current fallback. No new engine/fallback resurrected without request.

## 10. Current deliverable / next action

Cleanup secured locally; READ-ONLY audit and integration proposal delivered. No gameplay source changed, no integration branch/route implemented, no push/merge/deploy. Review architecture/profile and per-level stop gates before implementation. All new interfaces/names in this plan are proposals, not installed APIs or completed features.

Audit evidence on VM:
- `/home/agentops/.hermes/cache/delegation/subagent-summary-0-20261029_022914_008242.txt`
- `/home/agentops/.hermes/cache/delegation/subagent-summary-0-20261029_022942_754636.txt`
- cleanup runtime evidence: `/home/agentops/.hermes/cache/react-stage-preview/cleanup-evidence/`.

This planning document is on VM only; repository remains at secured cleanup commit. Implementation CHANGELOG0.0.5 records cleanup; no new gameplay release or academic decision was invented for this plan.
