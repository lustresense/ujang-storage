# Mobile Safari Drawer Clipping and Native UI Consistency

Lessons from real-world mobile web-app delivery:

## 1. Mobile Safari Drawer Clipping / 20px Left Sliver Bug
- **Symptom:** Right slide-in drawer glitches on iOS Safari — background blurs, but drawer is trapped at the left viewport edge showing only a 15–20px sliver.
- **Root Cause:**
  1. Component inherits legacy classes (e.g., `.sidebar-backdrop` and `.sidebar-panel`) with `justify-content: flex-start` and keyframe `translateX(-20px)`. WebKit applies `flex-start` over `flex-end`.
  2. Drawer is rendered inside a parent container with CSS `transform` or `animation`, making it the containing block for `position: fixed`.
- **Mandatory Solution:**
  1. **Isolate Classes:** Eliminate legacy `.sidebar-*` classes. Use dedicated drawer classes (`.quick-settings-backdrop` and `.quick-settings-panel`).
  2. **Portal to Root DOM:** Wrap with `renderPortal(drawerJSX, document.body)`. Use a test-safe portal helper:
     ```tsx
     const renderPortal = (children: React.ReactNode) => {
       if (typeof document !== "undefined" && document.body) {
         return createPortal(children, document.body);
       }
       return children;
     };
     ```
  3. **Backdrop & Panel CSS:**
     - Backdrop: `position: fixed !important; inset: 0 !important; z-index: 1000 !important; display: flex !important; justify-content: flex-end !important; align-items: stretch !important; overflow: hidden !important;`
     - Panel: `position: relative !important; width: min(360px, 86vw) !important; max-width: 86vw !important; height: 100dvh !important; border: none !important; box-shadow: -8px 0 36px rgba(0,0,0,0.28) !important; padding: calc(20px + env(safe-area-inset-top, 0px)) 20px calc(24px + env(safe-area-inset-bottom, 0px)) 20px !important; animation: slideDrawerFromRight 0.25s cubic-bezier(0.16, 1, 0.3, 1) both !important;`
     - Keyframe: `from { transform: translate3d(100%, 0, 0); } to { transform: translate3d(0, 0, 0); }`

## 2. Global Native App Consistency Across All Pages
- **Principle:** When a core screen (e.g., Al-Qur'an reader) achieves a praised borderless "native app" feel, ALL other screens (Dashboard, Catalog, Schedule, Account/Profile) must be unified to that exact standard:
  - Remove perimeter outline borders from all cards (`.card`, `.stat`, `.book-card`, `.prayer-strip`, `.collect-card` -> `border: none !important; box-shadow: 0 2px 14px rgba(10,25,12,0.04);`).
  - Convert navigation icons (back `chev-left`, close `x`, menu `menu`) to clean borderless touch targets (`border: none !important; background: transparent !important; color: var(--text) !important;`).
  - Strip inline hardcoded `border: 1px solid` from sub-pages (`AccountPage.tsx`).
  - Preserve internal row dividers (`border-bottom: 1px solid var(--border)`).
