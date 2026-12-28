# Natural Gesture Detection & Video QA Workflow

Techniques for real-world gesture recognition (MediaPipe / WebRTC) and video inspection.

## 1. Video QA via LLM Vision Frame Extraction
When users submit video recordings (`.mp4`) demonstrating gesture failures:
1. Extract keyframes at 1-2 fps to cache:
   ```bash
   mkdir -p ~/.hermes/cache/video_frames
   ffmpeg -i ~/.hermes/cache/videos/<id>.mp4 -vf "fps=1" ~/.hermes/cache/video_frames/frame_%02d.jpg
   ```
2. Inspect key frames using `vision_analyze` to observe:
   - User posture, hand visibility, palm orientation.
   - Movement direction (horizontal vs. vertical vs. diagonal).
   - On-screen tracking reticle and progress ring fill level.
3. Purge extracted frame cache immediately after analysis to maintain clean storage:
   ```bash
   rm -rf ~/.hermes/cache/video_frames
   ```

## 2. Multi-Axis Natural Gestures & Reversal Asymmetry
- **Synthetic Test Bias**: Test suites almost universally simulate pure horizontal sinusoids (`x = 0.5 + sin(t)`, `y = 0.5`), masking vertical and diagonal motion failures.
- **Natural Greeting (IRL Waving)**: Users frequently greet or wave by lowering and raising the hand vertically (dip and raise: "nurunin tangan, terus naikin lagi") or waving diagonally.
- **Axis Blindness**: Always track both `x` and `y` in landmark history samples. A detector that only samples `s.x` yields 0 swings during vertical greetings.
- **Reversal Count vs. Gesture Completion**:
  - A single "down, then up" (or "up, then down") motion produces exactly ONE direction reversal (`countSwings = 1`).
  - Requiring `MIN_REVERSALS = 2` forces the user to repeat the motion multiple times (down-up-down-up) before triggering.
  - For vertical greetings, allow completion on `ySwings >= 1` when paired with an adequate vertical span (`ySpan >= leg`), distinguishing a deliberate dip-and-raise from a one-way slide or hand entrance.
