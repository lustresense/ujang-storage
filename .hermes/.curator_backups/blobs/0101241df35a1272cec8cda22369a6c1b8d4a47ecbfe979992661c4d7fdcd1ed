# Next.js SSG + Canvas UI QA over SSH Tunnel

Techniques and pitfalls verified on WSL PC <-> VM111 Playwright runs:

## 1. Next.js Static Export (SSG) Clean URL Serving
- Problem: `next build` with static export (`output: 'export'`) outputs `/route.html` inside `out/`. Standard `python3 -m http.server` looks for directory `/route/` and returns 404 for clean paths without `.html`.
- Solution: Run a clean-URL handler that rewrites extensionless paths to `.html`:
  ```python
  import http.server, os, urllib.parse

  class CleanURLHandler(http.server.SimpleHTTPRequestHandler):
      def translate_path(self, path):
          clean_path = urllib.parse.urlsplit(path).path
          base_path = super().translate_path(path)
          if not os.path.exists(base_path) and os.path.exists(base_path + ".html"):
              return base_path + ".html"
          return base_path

  http.server.HTTPServer(("", PORT), CleanURLHandler).serve_forever()
  ```
  Alternatively, run `npx serve -s out -l <PORT>`.

## 2. Canvas UI Gating (Simulating Strokes Before Submit)
- Problem: Canvas-based drawing applications often disable CTA buttons (e.g. "Tebak Gambarku") until real ink is drawn (`hasInk === true`). Pure DOM clicks on disabled buttons fail.
- Solution: Synthesize mouse drag strokes across the canvas bounding box:
  ```python
  canvas = page.locator("canvas.draw-canvas")
  box = canvas.bounding_box()
  sx = box["x"] + box["width"] * 0.4
  sy = box["y"] + box["height"] * 0.5
  page.mouse.move(sx, sy)
  page.mouse.down()
  page.mouse.move(sx + 250, sy, steps=10)
  page.mouse.up()
  page.wait_for_timeout(300)
  # Now submit button is enabled
  page.locator('[data-testid="btn-submit-drawing"]').click()
  ```

## 3. Floating Modal vs Canvas Tools Dock Layout
- When verifying floating popups (e.g. Top-3 HITL evaluation popup on top-left), ensure persistent canvas toolbars (kuas, hapus, undo, redo) do not collide.
- Best practice: Dock toolbar to the opposite edge (`right: 20px; top: 50%`) with high z-index and no full-screen backdrop, keeping the canvas visible behind the popup.
