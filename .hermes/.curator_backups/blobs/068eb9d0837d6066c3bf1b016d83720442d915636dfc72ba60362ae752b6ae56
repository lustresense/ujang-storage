# Tauri v2 Windows MSI & PE Binary Asset Extraction

Techniques for static reverse engineering and architectural analysis of Windows desktop applications built with Tauri v2 (`tauri-apps`), packaged in MSI installers.

## 1. Extracting Installer Artifacts (Linux / Headless)
Windows MSI installers are OLE compound documents containing compressed Microsoft Cabinet (`.cab`) streams.
- **Direct 7-Zip extraction:**
  ```bash
  # Using standalone 7zz console binary
  7zz x app.msi -o/path/to/extracted/ -y
  ```
- **OLE stream carving fallback (Python):**
  If `msitools` or `cabextract` is absent:
  ```python
  import olefile
  ole = olefile.OleFileIO('app.msi')
  # Look for the largest binary stream (often non-ASCII or "!_Stream")
  cab_stream = [s[0] for s in ole.listdir() if ole.get_size(s[0]) > 1024*1024][0]
  cab_data = ole.openstream(cab_stream).read()
  with open('app.cab', 'wb') as f:
      f.write(cab_data)
  # Extract app.cab using 7zz
  ```

## 2. Identifying Runtime & Stack
Inspect the extracted PE32+ `.exe` file (`Path`):
- **Tauri indicators:** Search strings for `tauri`, `wry`, `tao`, `webview2`, `crates.io-.../tauri-`.
- **Crate inventory:** Extract cargo registry markers `crates.io-...\\<crate-name>-<version>` to map all backend capabilities (`rusqlite`, `cpal`, `reqwest`, `tokio`, `windows`, etc.).

## 3. Extracting Frontend Assets from Tauri v2 PE `.rdata`
Tauri v2 bundles web assets using `EmbeddedAssets` (`tauri_utils::assets`), storing a compile-time `phf::Map` where each asset is compressed with **Brotli**:
- **Location:** Packed in the `.rdata` section.
- **Structure:** File path literal (e.g. `/assets/index-[hash].js`, `/index.html`, `/assets/index-[hash].css`) immediately followed by raw Brotli compressed stream.
- **Extraction script:**
  ```python
  import brotli

  with open('app.exe', 'rb') as f:
      data = f.read()

  # Find asset marker
  marker = b'/assets/index-UhsVOjpy.js'
  pos = data.find(marker)
  stream_start = pos + len(marker)

  # Find next asset boundary or decompress slice
  decompressed_js = brotli.decompress(data[stream_start:stream_start + 500000])
  with open('extracted_app.js', 'wb') as f:
      f.write(decompressed_js)
  ```

## 4. Recovering Tauri IPC Commands & Endpoints
- **Frontend Invoke Scanner:**
  In bundled/minified JS, Tauri's `invoke()` is often aliased (e.g., `C('command_name', args)` or `invoke('command_name')`).
  Scan JS for invoke calls:
  ```python
  import re
  commands = set(re.findall(r'C\([`"\']([a-zA-Z0-9_]+)[`"\']', js_content))
  ```
- **Backend Rust Commands Scanner:**
  Scan PE binary for Rust module paths like `src\\commands\\<module>.rs` to reveal full backend API surface and third-party integrations (OAuth usage, local sqlite token/database locations, Win32 shell hooks).
