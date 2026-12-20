# Touchless NUI Web Interaction & Spatial Ergonomics Guide

Design principles and cognitive ergonomics for camera-based hand tracking and Human-in-the-Loop (HITL) web applications.

---

## 1. NUI Classification: Embodied Interaction vs VR Immersion

- **Distinction:** A 2D web-based hand-gesture interface is **not** Immersive Virtual Reality (VR/XR) and should not be classified as such in academic or product documentation.
- **Accurate Terminology:** Classify as a **Touchless Natural User Interface (NUI)** utilizing **Kinesthetic / Embodied Interaction**.
- **Vestibular Motion Sickness:** Cybersickness caused by visual-vestibular conflict is virtually absent in 2D fixed-plane canvas games. Instead, the primary ergonomic hazards are **Gorilla Arm Syndrome** (deltoid muscle fatigue) and **Saccadic Eye Fatigue** (rapid ocular refocusing across disparate screen corners).

---

## 2. Preventing Saccadic Eye Fatigue (Anti-Ping-Pong Layout)

### The Problem
Placing status legends, preview cameras, and decision cards across four opposing corners forces continuous rapid eye saccades (>1200px distance), causing cognitive overload and visual exhaustion.

### Principles:
1. **Co-Location of Input & Evaluation (Split-Attention Effect - Sweller):**
   - Place AI prediction hypotheses (Top-3) directly in or adjacent to the drawing canvas column (left column), not in the opposite top-right corner.
   - The user must be able to visually compare their sketch thumbnail with AI candidate labels without turning their head or shifting gaze across the screen.
2. **Reading Gravity & Cause-Effect Flow (Gutenberg Diagram):**
   - **Left Column (Cause / Creation):** Canvas drawing, gesture legends, and Top-3 HITL evaluation.
   - **Right Column (Consequence / Manifestation):** Physics game stage, stickman character, and world obstacles.
   - Preserves natural left-to-right cognitive momentum: Sketch & Decide (Left) $\to$ Manifest & Play (Right).

---

## 3. Passive HUD Legends vs Interactive Buttons

### Critical Interaction Pitfall
In a contactless gesture interface where actions (Draw, Erase, Undo, Redo) are invoked via distinct hand poses in the camera's central sweetspot:
- **Do not design toolbar icons as targets the user must reach for or click with gestures.**
- Forcing users to move their hands to the extreme left/top edge to "click" tools causes **FOV clipping** (hands exit the webcam frame, breaking MediaPipe tracking).

### Best Practice:
- Style the toolbar as a **Passive HUD Legend / Status Indicator**.
- Keep it docked vertically along the outer margin of the canvas.
- The icons remain dim/muted by default and automatically illuminate/highlight when the corresponding gesture is actively held in the center of the camera.
- In-place reticle feedback (color transitions directly at the canvas cursor) ensures the user never has to take their eyes off the drawing area.
