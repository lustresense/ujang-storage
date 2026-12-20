# SPA Prototype Entrypoint and State Parity

Rules for porting full-app HTML prototypes into existing SPAs without leaving legacy marketing wrappers or triggering premature onboarding bounces.

## 1. Root Route (`/`) Entry Point Audit
- When an HTML prototype defines a full single-page application (contextual headers per tab, bottom navigation dock, no global top bar), the SPA root route `/` must immediately render the prototype's primary application view (e.g., `Beranda` / `DashboardPage`).
- Never leave legacy marketing landing pages (`LandingPage`), obsolete top navigation pills (`LandingNavbar`, `AppHeader`), or legacy hero cards mounted at `/`.
- Auditing sub-routes (`/dashboard`, `/schedule`, `/reader`, `/prayer`) in isolation without auditing the root URL `/` causes false acceptance while live users landing on `https://.../` still see broken legacy wrappers.

## 2. Default & Initial State Parity
- When prototype HTML specifies an active initial state (e.g. 30-day default plan, sample user profile, day-1 reading schedule), the SPA context must mirror this initial state by default.
- If default state leaves core data `null`, route guards (e.g., `if (!hasPlan && isProtected) redirect('/posisi')`) will forcibly bounce first-time visitors or clients with cleared/legacy localStorage away from the prototype's primary shell into legacy wizards.
- Always provide fallback defaults in state hydration (`loadStateForMode`) so missing or legacy null fields automatically populate with the canonical initial plan rather than kicking users out of the main view.

## 3. Shell & Top Navbar Replacement
- Check whether the prototype uses a global top navigation bar or contextual per-page headers.
- If the prototype specifies no global top bar (e.g. `home-header` with `Assalamualaikum` on the home page and contextual headers per tab, with navigation exclusive to a floating bottom dock), completely remove legacy global headers (`AppHeader`, `LandingNavbar`) across all routes.
- Verify both authenticated/plan-active and unauthenticated/guest/first-run initial views against the prototype DOM.

## 4. Zero-Narration Fix Execution on Parity Mismatches
- When an obvious visual or routing mismatch is flagged by the user or identified in audit screenshots, never emit an intermediate turn promising future action ("Tindakan perbaikan: 1... 2... Lanjut eksekusi sekarang").
- Apply the code/routing/style patch immediately in the same turn, run the build/typecheck, take a fresh browser screenshot, and report the verified deliverable with artifact paths.
