# Preview activation versus Git delivery

## Release-state reporting

Always distinguish committed, pushed, served at origin, and verified on public domain. A GitHub push does not activate a dev domain. When deployment was excluded, explicitly state that the domain still serves the previous build. After explicit authorization, activate only the agreed preview, not production.

## Minimal activation verification

1. Inspect worktree HEAD/status, current port listener owner, process serving directory, and rollback command. Preserve the baseline checkout, tunnel, DNS, and firewall. Identify the exact listener before stopping it; avoid broad process kills.
2. Build the approved worktree. Record the subprocess return code independently of output formatting; Python CompletedProcess uses returncode. A reporting exception is not proof the build failed or passed.
3. Serve the export on the existing tunnel origin, bound to loopback. For Next.js export clean URLs, map extensionless GET and HEAD paths to existing .html files through send_head.
4. Probe the public HTTPS domain with a real browser. Exercise the changed interaction, assert distinguishing DOM markers, collect console/page errors, and record serving directory plus commit SHA. HTTP 200 alone cannot distinguish stale output.
5. Report what is now live, link the affected route, and mention reload only after public verification. Keep operational activation separate from source modifications.

## Floating drawing UI acceptance

Compare camera and toolbar bounding boxes before prediction, during PREDICTING/EVALUATING, and after Redraw. Require consistent edge offsets, stable dimensions, retained canvas/strokes, no Top-3 before explicit submission, and obsolete catalog panels absent from the DOM rather than covered by CSS. Do not alter camera styling/function or source anchors that already pass. Do not generalize one viewport's measurement to all viewports.

## Evidence honesty

Record current test counts and exit codes; preserve existing warnings in the report. JSDOM canvas warnings are not browser errors. Remote backup listing, local bundle creation, and verified cloud restore are separate evidence levels. Save checksum and manifest artifacts rather than merely printing them. Do not claim subsequent scheduled backup coverage until inspected.
