# Mobile Layout & CSS Collision Defense

## 1. Global Selector Collision in Multi-Surface Apps
When an application houses both an application shell (e.g., dashboard, reader, tools) and standalone marketing/landing pages, generic class names (like `.hero`, `.frame`, `.card`) in global token stylesheets can collide catastrophically.
- **Symptom**: A standalone page's section inherits unwanted layout styles (e.g., `display: flex; flex-direction: column; justify-content: center`) from an app card style, along with pseudo-elements (`::before` circles/watermarks).
- **Flexbox Min-Content Collapse**: In a column flex container without explicit `width: 100%`, a child with `margin: 0 auto` overrides stretch and collapses to its minimum content width (often 30px–50px on mobile), causing multiline headings and paragraphs to break letter-by-letter into vertical slivers.
- **Remedy**:
  1. Scope standalone page styles under a strict root wrapper (e.g., `.landing-root`).
  2. Explicitly override conflicting properties on shared classes:
     ```css
     .landing-root .hero {
       display: block !important;
       background: transparent !important;
       min-height: 0 !important;
       overflow: visible !important;
       position: static !important;
     }
     .landing-root .hero::before {
       display: none !important;
     }
     .landing-root .frame {
       width: 100% !important;
       box-sizing: border-box;
     }
     ```

## 2. Silent CSS Variable Failures
- `calc(100% - 2 * var(--gut))` fails silently if `--gut` is not defined on the root element or wrapper. Browsers treat the entire property declaration as invalid at computed-value time, reverting to initial/auto and collapsing widths or breaking sticky navigation centering.
- Always provide fallback values in calculations (`var(--gut, 22px)`) and declare complete token suites in both light and dark modes within the scoped root.

## 3. Mobile Viewport & Body Scroll Locking
- If the core app shell locks body scrolling for mobile bottom navigation (e.g., `body { height: 100dvh; overflow: hidden; }`), standalone pages that live outside the scrollable shell container will be completely unscrollable.
- Toggle a route-level body class (e.g., `body.landing-mode`) and explicitly restore document flow:
  ```css
  body.landing-mode {
    height: auto !important;
    min-height: 100% !important;
    overflow-y: auto !important;
    overflow-x: hidden !important;
  }
  ```

## 4. Build vs. Served Asset Verification
- Building to isolated cache paths (`~/.hermes/cache/...`) is necessary for non-destructive headless test runs.
- However, when testing public URLs, verify the actual served `dist` directory and HTTP response asset hashes. Do not declare a UI layout fix live until the canonical served bundle has been compiled, served, and verified directly on the public domain.
