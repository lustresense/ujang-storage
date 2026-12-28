# Win32 Layered Window Composition & Remote Capture Rules

## 1. Win32 Layered Window (`WS_EX_LAYERED`) Pitfalls
- **`SetLayeredWindowAttributes` vs `UpdateLayeredWindow`:**
  - Calling `SetLayeredWindowAttributes` marks the window for standard GDI redirection, but GDI calls via `GetDC` + `SetDIBitsToDevice` outside `WM_PAINT` (without `BeginPaint`/`EndPaint`) will NOT commit to the screen in DWM.
  - Calling `SetLayeredWindowAttributes` permanently blocks subsequent calls to `UpdateLayeredWindow` on that HWND (fails with error code 87 / `ERROR_INVALID_PARAMETER`).
  - **Best Practice for Docks/Overlays:** Do NOT call `SetLayeredWindowAttributes`. Use `UpdateLayeredWindow` with a 32-bit DIBSection (`CreateDIBSection` + `CreateCompatibleDC`) and `ULW_ALPHA`.
- **DWM Backdrop Incompatibility:**
  - Setting `DWMWA_SYSTEMBACKDROP_TYPE` (`DWMSBT_TRANSIENTWINDOW`) on a `WS_EX_LAYERED` window causes DWM to suppress or misrender the layered GDI surface on Windows 11. Omit system backdrops on layered GDI docks.
- **Premultiplied Alpha:**
  - If `BLENDFUNCTION.AlphaFormat = AC_SRC_ALPHA`, pixel RGB values must be premultiplied and high byte must be alpha (`0xAARRGGBB`). If high byte is `0x00`, the window renders 100% transparent. If uniform window opacity is desired, set `AlphaFormat = 0` and use `SourceConstantAlpha: 245`.

## 2. Capturing `WS_EX_LAYERED` Windows from PowerShell / CLI
- Standard `.NET Graphics.CopyFromScreen()` uses `BitBlt` with `SRCCOPY` (`0x00CC0020`), which silently OMITS all `WS_EX_LAYERED` windows (transparent docks, widgets, floating tools).
- **Remedy:** Use native `BitBlt` with `SRCCOPY | CAPTUREBLT` (`0x00CC0020 | 0x40000000 = 0x40CC0020`):
  ```powershell
  Add-Type -ReferencedAssemblies "System.Drawing.dll" @"
  using System;
  using System.Drawing;
  using System.Runtime.InteropServices;
  public class ScreenCap {
      [DllImport("user32.dll")] public static extern IntPtr GetDesktopWindow();
      [DllImport("user32.dll")] public static extern IntPtr GetWindowDC(IntPtr hWnd);
      [DllImport("user32.dll")] public static extern int ReleaseDC(IntPtr hWnd, IntPtr hDC);
      [DllImport("gdi32.dll")] public static extern bool BitBlt(IntPtr hdcDest, int nXDest, int nYDest, int nWidth, int nHeight, IntPtr hdcSrc, int nXSrc, int nYSrc, uint dwRop);
      public const uint SRCCOPY = 0x00CC0020;
      public const uint CAPTUREBLT = 0x40000000;
      public static void Capture(string path) {
          int w = 1920, h = 1080;
          IntPtr desk = GetDesktopWindow();
          IntPtr deskDC = GetWindowDC(desk);
          Bitmap bmp = new Bitmap(w, h);
          Graphics g = Graphics.FromImage(bmp);
          IntPtr memDC = g.GetHdc();
          BitBlt(memDC, 0, 0, w, h, deskDC, 0, 0, SRCCOPY | CAPTUREBLT);
          g.ReleaseHdc(memDC);
          g.Dispose();
          ReleaseDC(desk, deskDC);
          bmp.Save(path);
          bmp.Dispose();
      }
  }
  "@
  [ScreenCap]::Capture("C:\path\to\output.png")
  ```
