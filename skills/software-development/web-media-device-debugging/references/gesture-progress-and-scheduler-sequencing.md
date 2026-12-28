# Gesture Progress Feedback & Dual-Model Scheduler Sequencing

Techniques for real-time webcam gesture detection (MediaPipe) and responsive UI feedback.

## 1. Loop Ordering: Secondary Models Must Update Unconditionally
When using an `InferenceScheduler` where a primary model (e.g. hand landmark detection at 30 FPS) yields frames to a secondary model (e.g. face detection at 4 FPS) on starvation:
```typescript
// BAD: If primary yields (result === null), loop returns early and never updates face!
const result = pollDetection(HAND_LANE);
if (!result) return;
face.update(); // Deadlock: face never runs -> secondaryStarved stays true -> hand FPS drops to ~1.8!

// GOOD: Update secondary clock unconditionally before polling primary
face.update();
const result = pollDetection(HAND_LANE);
if (!result) return;
```

## 2. Immediate Visual Feedback vs. Reversal Detection
- Discrete turn counting (`swings / MIN_REVERSALS`) leaves the UI progress ring at 0% during the user's entire first swing.
- Real users assume the system is dead or unresponsive when the progress indicator does not budge on movement.
- **Solution**: Compute partial progress from the continuous stroke span:
```typescript
const span = Math.max(...xs) - Math.min(...xs);
const strokeProgress = Math.min(1, span / leg);
const partial = (strokeProgress * 0.4) / MIN_REVERSALS;
const progress = Math.min(1, (swings / MIN_REVERSALS) + partial);
```
- The trigger condition remains strict (`swings >= MIN_REVERSALS`), but the user sees the ring light up and track their hand motion from frame 1.
