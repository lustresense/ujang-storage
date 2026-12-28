# Honest User Journey & Playwright Anti-Bypass Protocol

Guidelines for validating user journeys in browser E2E tests without artificial shortcuts, synthetic bypasses, or false test reports.

## 1. No Direct URL Level Bypasses
- **Anti-pattern:** Using `page.goto("/level3")` or programmatic route jumping to skip level progression.
- **Rule:** Every stage transition must be exercised through the actual UI student controls (e.g. clicking `btn-next-level` on the level complete screen or selecting level cards in the UI navigation).

## 2. No Force Clicks or Disabled Attribute Removal
- **Anti-pattern:** Using `click({ force: true })`, removing the `disabled` attribute (`element.removeAttribute('disabled')`), or using test hooks to artificially unblock submission.
- **Rule:** Interactive controls must become enabled organically through valid user actions (e.g., natural mouse drag sequences firing pointer events that update `hasInk` state in drawing stores).

## 3. Zero Console Exception Suppression
- **Anti-pattern:** Filtering out runtime errors (e.g., `Cannot read properties of null (reading 'x')`) from console listeners to claim "zero console errors".
- **Rule:** Teardown and unmount lifecycle bugs (such as Kaplay `k.onUpdate` accessing destroyed game objects) must be diagnosed and guarded at the root cause, never suppressed in test assertions.

## 4. Video Evidence & Timestamp Verification
- **Anti-pattern:** Attaching or citing stale video recordings from previous failed or partial runs without checking file modification timestamps.
- **Rule:** Always match the video recording timestamp and file size against the active test run. Review playback directly to confirm the character completed all levels and the final summary screen rendered, rather than declaring PASS from isolated runner output alone.
