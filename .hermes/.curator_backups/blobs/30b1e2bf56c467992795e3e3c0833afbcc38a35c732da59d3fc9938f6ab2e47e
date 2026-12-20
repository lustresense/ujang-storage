# Interactive canvas and motion acceptance

## Scope and corrections
When the user requests one screen first, freeze unrelated cards/pages. Snapshot tracked hashes and existing dirty work, scope shared CSS to that screen, compare after edits. Do not fix unrelated entry screens merely to obtain green tests. Acknowledge a user correction before another long investigation. Never counter a missing-motion report with an open-card screenshot or duration test.

## Canvas measurement
Measure backing width/height, CSS bounding rect, DPR, computed image-rendering, logical world size and camera transform. Density must cover displayed CSS pixels times DPR. Preserve proportions using s=min(viewportW/worldW,viewportH/worldH), offsetX=(viewportW-worldW*s)/2 and offsetY=(viewportH-worldH*s)/2. Pointer world coordinates are (localX-offsetX)/s, (localY-offsetY)/s. Include any bitmap object-fit inset if present. Resize must preserve gameplay state. Inspect installed renderer API rather than guessing lifecycle or resize return values.

Compare identical image regions at equal magnification; verify full-frame coordinates before cropping Retina screenshots. Avoid claiming zero aliasing. Video compression is not adequate sharpness evidence; pair recording with full-resolution screenshots and measured backing dimensions.

## Motion and movement proof
Record requested phases on the exact route. Capture normal and reduced-motion preferences separately; never silently disable accessibility preferences. Final state, unit duration, longer screenshot delay, HTTP200 do not prove visible animation.

Exercise real drawing/selection/confirmation and explicit fallback selection before movement checks. Assert both X directions, airborne Y, release/blur/pointercancel/lostcapture and simultaneous held controls. Mobile overlays may intercept controls despite visibility. Hit-test actual button centers before relocating scoped gameplay controls.

For brief transitions, atomically return the observed coordinates from wait_for_function, e.g. return y<threshold?{...dataset}:false. A later read can miss the airborne frame. Preserve failures and distinguish a sampling race from product failure using evidence, not by weakening assertions.

## Reporting
Use unique run directories. Parse structured results and exceptions, not exit code alone. Failed full-suite runs remain failed even when targeted retests pass. Desktop entry followed by portrait resize verifies gameplay responsiveness, not direct-mobile end-to-end entry. Report existing entry blockers without editing prohibited screens. Timed keepalive expiry is not persistent tunnel health; localhost and public-route reachability are separate checks.

These are acceptance techniques, not evidence that any particular current build or public domain passes.
