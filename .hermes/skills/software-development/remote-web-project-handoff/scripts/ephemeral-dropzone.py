#!/usr/bin/env python3
"""
Ephemeral Drag-and-Drop Web Upload Receiver for Fast Inbound Transfers.
Zero dependencies (Python 3 stdlib only).
Binds to VPN/LAN interface for easy browser upload when SCP/messaging caps fail.
"""

import os
import sys
import argparse
from http.server import HTTPServer, BaseHTTPRequestHandler
import cgi

HTML_PAGE = """<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Ujang Dropzone - File Upload</title>
    <style>
        body {
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
            background: #0f172a;
            color: #f8fafc;
            display: flex;
            align-items: center;
            justify-content: center;
            min-height: 100vh;
            margin: 0;
            padding: 20px;
            box-sizing: border-box;
        }
        .container {
            background: #1e293b;
            border-radius: 16px;
            padding: 32px;
            width: 100%;
            max-width: 500px;
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.5);
            border: 1px solid #334155;
            text-align: center;
        }
        h1 { font-size: 1.5rem; margin: 0 0 8px; color: #38bdf8; }
        p { color: #94a3b8; font-size: 0.95rem; margin-bottom: 24px; }
        .drop-zone {
            border: 2px dashed #0284c7;
            border-radius: 12px;
            padding: 40px 20px;
            background: #0f172a;
            cursor: pointer;
            transition: all 0.2s ease;
        }
        .drop-zone.dragover { border-color: #38bdf8; background: #1e3a5f; }
        .drop-icon { font-size: 48px; margin-bottom: 12px; }
        input[type="file"] { display: none; }
        .file-info { margin-top: 16px; font-weight: 600; color: #e2e8f0; word-break: break-all; }
        button {
            margin-top: 24px; width: 100%; padding: 14px;
            background: #0284c7; color: white; font-size: 1rem; font-weight: 600;
            border: none; border-radius: 8px; cursor: pointer; transition: background 0.2s;
        }
        button:hover { background: #0369a1; }
        button:disabled { background: #475569; cursor: not-allowed; }
        .progress-bar {
            width: 100%; height: 8px; background: #334155; border-radius: 4px;
            margin-top: 20px; overflow: hidden; display: none;
        }
        .progress-fill { height: 100%; width: 0%; background: #38bdf8; transition: width 0.1s; }
        #status { margin-top: 16px; font-size: 0.95rem; }
        .success { color: #4ade80; font-weight: bold; }
        .error { color: #f87171; font-weight: bold; }
    </style>
</head>
<body>
    <div class="container">
        <h1>Ujang Dropzone</h1>
        <p>Drop file arsip/zip ke sini untuk transfer langsung ke server</p>
        <div class="drop-zone" id="dropZone">
            <div class="drop-icon">📦</div>
            <div id="dropText">Klik atau Drag & Drop file ke sini</div>
            <div class="file-info" id="fileInfo"></div>
            <input type="file" id="fileInput">
        </div>
        <div class="progress-bar" id="progressBar">
            <div class="progress-fill" id="progressFill"></div>
        </div>
        <div id="status"></div>
        <button id="uploadBtn" disabled>Upload ke Server</button>
    </div>
    <script>
        const dropZone = document.getElementById('dropZone');
        const fileInput = document.getElementById('fileInput');
        const fileInfo = document.getElementById('fileInfo');
        const dropText = document.getElementById('dropText');
        const uploadBtn = document.getElementById('uploadBtn');
        const progressBar = document.getElementById('progressBar');
        const progressFill = document.getElementById('progressFill');
        const status = document.getElementById('status');
        let selectedFile = null;

        dropZone.addEventListener('click', () => fileInput.click());
        dropZone.addEventListener('dragover', (e) => { e.preventDefault(); dropZone.classList.add('dragover'); });
        dropZone.addEventListener('dragleave', () => dropZone.classList.remove('dragover'));
        dropZone.addEventListener('drop', (e) => {
            e.preventDefault();
            dropZone.classList.remove('dragover');
            if (e.dataTransfer.files.length) handleFile(e.dataTransfer.files[0]);
        });
        fileInput.addEventListener('change', (e) => {
            if (e.target.files.length) handleFile(e.target.files[0]);
        });

        function handleFile(file) {
            selectedFile = file;
            const sizeMB = (file.size / (1024 * 1024)).toFixed(2);
            dropText.style.display = 'none';
            fileInfo.textContent = `${file.name} (${sizeMB} MB)`;
            uploadBtn.disabled = false;
            status.textContent = '';
        }

        uploadBtn.addEventListener('click', () => {
            if (!selectedFile) return;
            uploadBtn.disabled = true;
            progressBar.style.display = 'block';
            progressFill.style.width = '0%';
            status.className = '';
            status.textContent = 'Mengupload...';

            const formData = new FormData();
            formData.append('file', selectedFile);

            const xhr = new XMLHttpRequest();
            xhr.open('POST', '/upload', true);
            xhr.upload.onprogress = (e) => {
                if (e.lengthComputable) {
                    const percent = Math.round((e.loaded / e.total) * 100);
                    progressFill.style.width = percent + '%';
                    status.textContent = `Mengupload... ${percent}%`;
                }
            };
            xhr.onload = () => {
                if (xhr.status === 200) {
                    status.className = 'success';
                    status.textContent = '✅ File berhasil terupload ke server!';
                    uploadBtn.style.display = 'none';
                } else {
                    status.className = 'error';
                    status.textContent = '❌ Gagal upload: ' + xhr.responseText;
                    uploadBtn.disabled = false;
                }
            };
            xhr.onerror = () => {
                status.className = 'error';
                status.textContent = '❌ Terjadi error koneksi ke server.';
                uploadBtn.disabled = false;
            };
            xhr.send(formData);
        });
    </script>
</body>
</html>
"""

def make_handler(target_dir):
    class UploadHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(HTML_PAGE.encode("utf-8"))

        def do_POST(self):
            if self.path == "/upload":
                content_type = self.headers.get("Content-Type")
                if not content_type:
                    self.send_error(400, "Missing Content-Type")
                    return
                form = cgi.FieldStorage(
                    fp=self.rfile,
                    headers=self.headers,
                    environ={"REQUEST_METHOD": "POST", "CONTENT_TYPE": content_type}
                )
                if "file" not in form or not form["file"].filename:
                    self.send_error(400, "No file selected")
                    return
                file_item = form["file"]
                filename = os.path.basename(file_item.filename)
                dest = os.path.join(target_dir, filename)
                with open(dest, "wb") as f:
                    f.write(file_item.file.read())
                print(f"[Upload] Saved: {dest} ({os.path.getsize(dest)} bytes)", flush=True)
                self.send_response(200)
                self.send_header("Content-Type", "text/plain; charset=utf-8")
                self.end_headers()
                self.wfile.write(f"OK: {filename}".encode("utf-8"))
            else:
                self.send_error(404, "Not Found")
    return UploadHandler

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ephemeral upload receiver")
    parser.add_argument("--port", type=int, default=8080, help="Listen port")
    parser.add_argument("--host", default="0.0.0.0", help="Listen host")
    parser.add_argument("--dir", default="/tmp", help="Target upload directory")
    args = parser.parse_args()

    os.makedirs(args.dir, exist_ok=True)
    server = HTTPServer((args.host, args.port), make_handler(args.dir))
    print(f"Receiver listening on http://{args.host}:{args.port} -> saving to {args.dir}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
