# Anti-Slop Selected States and Header Quick Drawers

## 1. Selected and Expanded Container Styling (Anti-Slop Pattern)

### The Anti-Pattern (AI Slop Tell)
- When a card, session accordion, or table row expands or becomes selected, applying a heavy 2px+ saturated accent stroke (`border: 2px solid var(--accent)`).
- Adding high-contrast colored left/inset rails that distract from the content.
- Result: visually harsh, noisy, template-like UI that disrupts delicate color palettes.

### The Anti-Slop Alternative
- **Maintain Neutral Hairlines**: Keep a 1px border using muted neutrals (`rgba(0,0,0,0.08)` or `var(--border)`).
- **Subtle Surface Tint**: Shift the background fill slightly (e.g. `var(--bg-panel)` or `rgba(var(--accent-rgb), 0.04)`).
- **Soft Ambient Elevation**: Use low-opacity diffuse shadows (`box-shadow: 0 4px 20px -2px rgba(0,0,0,0.06)`).
- **Content-Driven Hierarchy**: Allow expanded content, typography contrast (e.g., strong font weight), and inner action buttons (solid CTA vs ghost action) to communicate active focus rather than a loud border.

## 2. Profile Quick-Settings Drawer vs Full-Page Navigation

### The Anti-Pattern
- Tapping a header user avatar immediately triggers a full-page route change to `/account` or `/settings`, disorienting the user away from their active dashboard or reading view.
- Providing a redundant sidebar menu containing links already present in a persistent bottom navigation dock.

### The Correct Pattern
- **Right-Hand Slide-in Drawer**: Tapping the top-right avatar opens a lightweight quick-settings sheet or drawer from the right edge.
- **Immediate Controls**: Houses frequent toggles (Theme: Auto/Light/Dark, Language: ID/EN, Prayer reminders, Cloud sync state).
- **Footer Deep Link**: A clean footer action ("Pengaturan lebih lanjut" / "Advanced Settings →") allows explicit navigation to the complete `/account` page for destructive or heavy actions (account reset, renaming, data export).
