# Editorial Teaser Design & Verification Delivery Rules

## 1. Anti-Slop Editorial Tone & Storytelling
- **Zero Hard-Selling:** When introducing unreleased apps, products, or upcoming moments (e.g. Ramadan countdown), never dump feature checklists or raw UI cards in teaser reels.
- **Narrative Structure:** Lead with anticipation, emotional anchor, or philosophical reflection (e.g., "Tinggal beberapa hari lagi... bukan tentang seberapa cepat sampai, tapi tentang hati yang tidak lagi tergesa").
- **Typography Standards:**
  - Strictly avoid generic cursive/script/handwriting fonts that feel like amateur AI templates.
  - Use clean, premium sans-serifs (such as Funnel Sans, Inter, Geist) with intentional weight pairing: light/hairline (300) for context/subtext, medium/semi-bold (600) for core hooks.
  - Set generous letter-spacing on small metadata markers (`0.18em` to `0.22em`, uppercase).
- **Pacing & Breathing Room:**
  - Allocate at least 3-4 seconds per thought block (90-120 frames at 30 fps).
  - Use subtle vertical drifts (`translateY` from 10px to -10px) paired with clamped opacity interpolations.
- **Minimalist Framing:**
  - Use deep matte dark backgrounds with subtle radial gradients (e.g., `#121815` into `#070908`).
  - Add ultra-subtle border frames (`rgba(..., 0.05)`) and sparse corner indices rather than heavy cards or drop shadows.

## 2. Verification-to-Delivery Pipeline (Anti-Stall)
- **Still Proofing is a Gate, Not a Finish Line:**
  - Extracting still frames (`remotion still ... --frame=X`) and inspecting via vision is solely for preflight approval of typography and layout.
  - As soon as the frame passes visual audit, **immediately execute the full render**:
    ```bash
    npx -p @remotion/cli remotion render src/index.ts <Composition> out/<name>.mp4 --concurrency=12
    ```
- **Automated Host Handoff:**
  - Copy rendered MP4 to VM cache:
    ```bash
    scp -P 2222 user@host:<repo>/out/<name>.mp4 /home/agentops/.hermes/cache/<topic>/<name>.mp4
    ```
  - Directly deliver to user in the response:
    `MEDIA:/home/agentops/.hermes/cache/<topic>/<name>.mp4`
  - Never leave the user waiting with unexplained silence (`???`) while sitting on audit artifacts.
