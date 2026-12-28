# Game Engine Mock & Component Guarding (KAPLAY / Kaboom)

Guidelines for preserving test harness compatibility when introducing new visual or optical rendering components into 2D game runtimes.

## 1. Asynchronous Asset Loading & Component Injection
In game runtimes where assets resolve asynchronously (e.g. `k.loadSprite(...)` returning a Promise):
- Creation or sprite rendering callbacks (`void inkAsset.then(...)`) often add components to scene objects (e.g., `k.anchor("center")`, `k.rotate(angle)`, `k.opacity(val)`).
- Full production engines (KAPLAY/Kaboom) support these component helpers.
- However, lightweight unit tests and kinematic test harnesses (e.g., `physicsHarness` in `runtime-density.test.ts`) typically mock only minimal core components (`pos`, `vec2`, `body`, `sprite`, `area`).

## 2. The Unhandled Rejection Failure Mode
If components are invoked unconditionally:
```typescript
art.add([
  k.sprite(spriteName),
  k.anchor("center"), // Crashes if k.anchor is undefined in mock
  k.pos(item.w / 2, item.h / 2),
  k.rotate(item.angle ?? 0), // Crashes if k.rotate is undefined in mock
]);
```
- The failure surfaces as an unhandled promise rejection (`TypeError: k.anchor is not a function`).
- In Vitest / Jest, unhandled rejections in async callbacks cause the entire test suite to fail (exit code 1) even if all individual assertions in other files pass.

## 3. Safe Component Guarding Pattern
Always guard optional or mockable component factories before adding them to scene objects:
```typescript
const comps: any[] = [k.sprite(spriteName)];
if (typeof k.anchor === "function") comps.push(k.anchor("center"));
comps.push(k.pos(item.w / 2, item.h / 2));
if (typeof k.rotate === "function") comps.push(k.rotate(item.angle ?? 0));
comps.push(k.scale(1 / INK_PIXEL_SCALE));
comps.push(k.opacity(plan.inkOpacity));
art.add(comps.filter(Boolean));
```

## 4. Test Harness Mock Synchronization
When adding new engine primitives to runtime renderers:
1. Update test mock definitions (`physicsHarness`) to provide stub implementations:
   ```typescript
   const empty = () => ({});
   const k: any = {
     // ...
     anchor: empty,
     rotate: empty,
     opacity: empty,
   };
   ```
2. Verify that mock physics/kinematic tests run cleanly with `--maxWorkers=1 --minWorkers=1`.
