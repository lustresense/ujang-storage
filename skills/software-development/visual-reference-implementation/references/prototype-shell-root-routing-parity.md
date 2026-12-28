# Prototype Shell and Root Route Parity

Guidelines for migrating full-app HTML prototypes into existing SPAs without leaving legacy marketing wrappers.

## 1. Root Route (`/`) Entry Point Audit
- When a prototype defines a full single-page application (with contextual headers and a bottom navigation dock), the root route `/` must render the prototype's primary application view directly (e.g. `Beranda`/`DashboardPage` or onboarding if first run).
- Never leave legacy marketing landing pages (`LandingPage`), obsolete top navigation pills, or legacy marketing hero cards mounted at `/`.
- Auditing individual deep sub-routes (`/dashboard`, `/schedule`, `/reader`, `/prayer`) without auditing the root entry experience will lead to false acceptance claims while users landing on `https://.../` still see broken legacy pages.

## 2. Shell & Top Navbar Replacement
- Check whether the prototype uses a global top navigation bar or contextual per-page headers.
- If the prototype specifies no global top bar (e.g. Khatmine v7.2 specifies `home-header` with `Assalamualaikum` on the home page and contextual headers per tab, with navigation exclusive to a floating bottom dock), completely remove legacy global headers (`AppHeader`, `LandingNavbar`) across all routes.
- Verify both authenticated/plan-active and unauthenticated/guest/first-run initial views against the prototype DOM.
