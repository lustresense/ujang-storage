# Mobile Safari Drawer Fixed-Pinning and Native Mobile UX

Lessons from real-world mobile web-app delivery:

## 1. WebKit/Safari iOS Drawer Layout Collapse & Fix
- **Symptom:** Right slide-in drawer glitches on iOS Safari — backdrop blurs, but drawer panel snaps to the left edge showing only ~20–60px.
- **Root Cause:**
  - In Safari iOS, combining `display: flex; justify-content: flex-end;` on the backdrop with `overflow-y: auto` / `-webkit-overflow-scrolling: touch` on a relative panel causes WebKit to fail flex-end positioning during transforms or touch events, defaulting to `left: 0`.
  - Component inherits legacy classes (`.sidebar-backdrop`, `.sidebar-panel`) with `justify-content: flex-start` or keyframes (`translateX(-20px)`).
- **Mandatory Solution:**
  1. **Direct Fixed Pinning:** Do NOT rely on flexbox alignment for right-docked drawers. Pin directly to the right edge:
     ```css
     .quick-settings-panel {
       position: fixed !important;
       top: 0 !important;
       right: 0 !important;
       bottom: 0 !important;
       left: auto !important;
       width: min(360px, 86vw) !important;
       max-width: 86vw !important;
       height: 100dvh !important;
       animation: slideDrawerFromRight 0.25s cubic-bezier(0.16, 1, 0.3, 1) both !important;
     }
     ```
  2. **Portal to Root DOM:** Always wrap with a test-safe portal helper:
     ```tsx
     const renderPortal = (children: React.ReactNode) => {
       if (typeof document !== "undefined" && document.body) {
         return createPortal(children, document.body);
       }
       return children;
     };
     ```
  3. **Purge Legacy Rules:** Completely remove old `.sidebar-*` and `@keyframes sidebarIn` rules from CSS bundles.

## 2. Profile Avatar Buttons: Strict Circle (50% Border-Radius)
- User direction: *"taampilan u atau profile yang dipencet trs jadi taskbar, itu jangan rounded, bulet aja"*.
- Profile/avatar trigger buttons on headers must use `border-radius: 50% !important; width: 44px; height: 44px; min-width: 44px; padding: 0; display: grid; place-items: center;`.
- Never use squircle or rounded rectangles (`border-radius: 12px` / `15px`), which look like desktop taskbar buttons instead of native profile avatars.

## 3. Brand Splash / IntroLoader Proportions & Window Reveal
- Wordmark/calligraphy logos in splash bumpers should stay compact on mobile (`width: min(44vw, 220px); max-width: 220px;`) rather than occupying huge viewports (`min(64vw, 360px)`).
- Exit transition: User direction: *"abis logo transisi itu kea jendela yg dibuka sliding keatas"*. Animate the entire overlay container upwards like an opening window curtain: `gsap.to(overlayRoot, { yPercent: -100, duration: 0.7, ease: 'power3.inOut' })` instead of a flat opacity fade.

## 4. Global Native App Consistency Across All Pages
- When a core screen achieves a praised borderless native feel, unify all other screens (Dashboard, Catalog, Schedule, Account/Profile) to that exact standard:
  - Remove perimeter outline borders from all cards (`border: none !important; box-shadow: 0 2px 14px rgba(0,0,0,0.05);`).
  - Convert navigation icons (back, close, menu) to clean borderless touch targets (`border: none !important; background: transparent !important; color: var(--text) !important;`).
  - Strip inline hardcoded `border: 1px solid` from sub-pages.
  - Preserve internal row dividers (`border-bottom: 1px solid var(--border)`).
