# Multi-Worker Visual QA & Runtime Gap Closing

Use when validating changes produced by multiple parallel subagents or feature branches before final deployment.

## 1. Catching Silent Runtime Gaps

Subagent workers editing isolated components frequently produce code that passes typecheck (`tsc`) and unit tests, yet crashes at runtime in the browser. Typical culprits:
- **Unquoted Switch Case Strings:** In TypeScript/JSX, writing `case volume-2:` instead of `case 'volume-2':` parses as mathematical subtraction (`volume - 2`), causing `ReferenceError: volume is not defined` when executed in browser.
- **Missing Shared Asset Implementations:** A worker references a new icon name (e.g. `icon="share-2"`), but the centralized icon repository (`Icon.tsx`) has no corresponding SVG path definition.
- **Theme Backdrop Contrast Inversion:** A color scheme that looks fine in dark mode may have illegible contrast in light mode when components inherit unexpected backdrop colors.

## 2. Active Console Error Capture in Playwright

Always attach a console listener and page error listener to detect fatal runtime exceptions immediately:

```python
errors = []
page.on("pageerror", lambda err: errors.append(f"PAGE_ERROR: {err}"))
page.on("console", lambda msg: errors.append(f"CONSOLE_{msg.type.upper()}: {msg.text}") if msg.type in ["error", "warning"] else None)

# Navigate and interact
await page.goto(url)
await page.wait_for_timeout(2000)

if errors:
    print("Detected browser runtime errors:")
    for err in errors:
        print(f"  - {err}")
```

## 3. Central Integration Responsibility

When parallel subagents finish:
1. Do not merge blindly based on unit test success.
2. Spin up the actual preview/production service and run a headless Playwright sweep with error trapping.
3. Patch any missing central assets (icons, shared css variables, guards) immediately as the integrating orchestrator.
4. Record an interactive video demonstration (`.mp4`) as incontrovertible proof for stakeholders.
