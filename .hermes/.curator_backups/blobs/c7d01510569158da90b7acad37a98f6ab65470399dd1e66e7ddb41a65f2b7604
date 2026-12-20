# Mobile Compass & Direction Dial UX Discipline

Learnings and proven implementation patterns for orientation-driven web apps and compass tools on mobile:

## 1. Auto-enable Sensor on View Entry
- **Issue:** Forcing users to locate and tap an "Enable compass" button or drag a manual slider breaks the native app feel and creates unnecessary friction.
- **Rule:** Automatically initiate compass sensor permissions and listeners when entering the orientation view:
  ```tsx
  useEffect(() => {
    if (view === "qibla") {
      void enableCompass();
    }
  }, [view]);
  ```
- **Cleanup:** Strip out redundant simulation range sliders from production screens. Keep only status strings (e.g. `Simulation mode` or `Compass active`) for accessibility and test suites.

## 2. Dial Perimeter Degree Markings
- **User Preference:** *"derajat2nya pindahin ke sekitar lingkaran compas aja"*.
- **Implementation:** Position cardinal points and degree ticks directly around the circumference of the compass disc (`.qibla-disc`), matching real navigation instruments:
  - Top (0° / 360°): `N 0°` (accent color)
  - Right (90°): `E 90°`
  - Bottom (180°): `S 180°`
  - Left (270°): `W 270°`
  - Intermediary ticks: `45°`, `135°`, `225°`, `315°`
- **Center Readout:** Display the live heading angle (`Math.round(heading)}°`) in bold typography inside the disc center (`.qibla-center`).

## 3. Orbiting Target Bearing Badge on the Ring
- Dock the target angle (e.g. Qibla `295°`) directly onto the outer ring via an orbiting marker with a badge:
  ```tsx
  <div
    className="qibla-bearing-marker"
    style={{ transform: `rotate(${(bearing - heading).toFixed(1)}deg)` }}
  >
    <span
      className="qibla-bearing-pin"
      style={{ transform: `translateX(-50%) rotate(-${(bearing - heading).toFixed(1)}deg)` }}
    >
      🕋 {bearing}°
    </span>
  </div>
  ```

## 4. Borderless Location Pickers in Headers
- **User Preference:** *"qibla finder gausah dikasih garis bawahnya"*.
- Buttons triggering location pickers in headers must be solid and borderless (`border: none !important; border-bottom: none !important; text-decoration: none !important;`). Avoid dashed bottom borders that look like web form stubs or hyperlinks.
