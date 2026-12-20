# Multimodal Input Composition & Touch D-Pad Engineering

Lessons from interactive web applications, browser games (KAPLAY/Phaser/Canvas), and educational SPAs combining camera NUI, touchscreens, and keyboard controls.

## 1. Input Composition Over Mode Gating

- **Pitfall**: Hiding on-screen touch buttons or disabling keyboard listeners behind an exclusive `mode === "fallback"` or `mode === "camera"` flag.
- **Problem**: When initializing in camera mode, mobile users (Safari iPhone) and keyboard users have zero controls visible on screen. If camera hand tracking drops or camera is unavailable, the player is completely frozen.
- **Architecture**:
  - Always compose inputs concurrently:
    ```typescript
    const left = keys.left || heldTouches.includes("left") || camera.left;
    const right = keys.right || heldTouches.includes("right") || camera.right;
    const jump = keys.jump || heldTouches.includes("jump") || camera.jump;
    controller.setInput({ left, right, jump });
    ```
  - Camera tracking loss should only set camera input to neutral; it must never pause, disable, or freeze manual button or keyboard controls.
  - On-screen touch buttons (`← Kiri`, `Kanan →`, `↑ Lompat`) must always be rendered and accessible during gameplay by default.

## 2. Mobile Safari (iOS) Touch & D-Pad Best Practices

- **Pointer Capture Safety**: Always wrap `setPointerCapture` in a `try / catch`:
  ```typescript
  onPointerDown={e => {
    e.preventDefault();
    try { e.currentTarget.setPointerCapture(e.pointerId); } catch {}
    heldPointers.current.set(e.pointerId, dir);
  }}
  ```
  Uncaught `DOMException: InvalidPointerId` occurs on iOS if the touch was canceled or interrupted before capture resolves.
- **Tactile Visual Feedback (`.is-pressed`)**:
  - CSS `:active` is notoriously unreliable on iOS Safari during active pointer capture.
  - Track active touch IDs in React state (`heldDirs`) and bind a CSS class:
    ```css
    .game-input-button.is-pressed {
      transform: translateY(2px) scale(0.96);
      background-color: #23211d !important;
      color: #fffaf0 !important;
    }
    ```
  - This provides instantaneous, confidence-building tactile feedback when tapping or holding buttons on touchscreens.
- **Preventing Gesture Hijacking**:
  - CSS rules on game canvases and control buttons:
    ```css
    touch-action: none;
    user-select: none;
    -webkit-user-select: none;
    -webkit-touch-callout: none;
    ```
  - Add `onContextMenu={e => e.preventDefault()}` to prevent long-press callout menus on iOS Safari.

## 3. Vitest / JSDOM PointerEvent Mocking

- **Pitfall**: JSDOM does not implement `window.PointerEvent`.
- **Symptom**: `fireEvent.pointerDown(btn, { pointerId: 2 })` creates a generic Event where `pointerId` is dropped (defaults to 0), causing multi-finger touch maps to collide on key `0`.
- **Fix**: Polyfill `window.PointerEvent` in test setup:
  ```typescript
  if (typeof window !== "undefined" && !window.PointerEvent) {
    class PointerEventPolyfill extends Event {
      pointerId: number;
      constructor(type: string, params: { pointerId?: number } = {}) {
        super(type, params);
        this.pointerId = params.pointerId ?? 0;
      }
    }
    window.PointerEvent = PointerEventPolyfill as any;
    globalThis.PointerEvent = PointerEventPolyfill as any;
  }
  ```
