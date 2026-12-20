# NUI Multi-Screenshot Audit & Intent Gating

## Overview
Guidelines for auditing and capturing Natural User Interface (NUI) interactions from sequential user screenshots and unstructured voice/chat feedback.

## 1. Multi-Screenshot Sequence Identification
- Verify image files using MD5 hashes and filesystem timestamps rather than relying on assumed filenames or upload orders.
- Map the complete lifecycle of sequential transitions (e.g. Drawing Canvas -> Pre-Prediction Trigger -> Stamp Generation -> Action Throw -> World Placement -> Failure Recovery Modal).
- Avoid generic placeholders or deferred review stubs in documentation when explicit screenshots have already been provided.

## 2. NUI Control Binding & Gesture Mapping
- For multi-choice action bars (e.g. Failure Recovery / "Jatuh ke Jurang" or Level Selection), map discrete finger counts (1, 2, 3 fingers) rather than cursor/mouse positioning.
- For primary commit actions (e.g. Guess Trigger, Throw, Place Object, Card Advance), pair thumb-up poses with mandatory circular progress ring confirmation to prevent accidental triggering.
- For reset, redraw, or rotation actions, use 5-finger open palm (high-five) with progress ring confirmation.
- For continuous spatial manipulation (e.g. moving placed objects or dragging actors), use pinch gestures with entry confirmation rings.

## 3. Intent Gating & Cross-Mode Isolation
- When the same gesture is overloaded across different screens (e.g. 5-finger palm for canvas redraw vs gameplay rotate vs top-3 candidate override):
  1. Define strict, mutually exclusive state machines per screen mode.
  2. Canvas drawing mode must strictly block thumb-up and open palm from touching ink strokes (gating brush activation only to valid pinch poses).
  3. Deactivate canvas drawing tools completely during modal dialogs or top-3 candidate panels.

## 4. Vision Tool Context Hygiene
- Avoid passing arbitrary or oversized bounding box coordinates (e.g. `region=[0,0,10000,10000]`) to vision tools, which can force large base64 serialization into the chat context and trigger context window overflow errors.
- Prefer direct image paths or external pre-cropped files for focused inspection.
