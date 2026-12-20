# Secure Context Requirements for Web APIs (Webcam, Mic, WebGPU)

Modern browsers (Chrome, Edge, Safari, Firefox) strictly restrict sensitive Web APIs to **Secure Contexts** (`https://` or `localhost`):

- `navigator.mediaDevices.getUserMedia` (Webcam / Microphone)
- WebGPU / Web Crypto / Storage access
- Clipboard reading/writing

## Common Failure Mode
When serving a development or preview server on a remote Linux host:
- Accessing via raw LAN or VPN/mesh IP (`http://100.x.x.x:3000` or `http://192.168.x.x:3000`): The browser completely disables `navigator.mediaDevices.getUserMedia` without showing any permission prompt.
- The web app usually logs `camera-unavailable` or catches an undefined property error.

## Resolution
1. **HTTPS Tunnel (Recommended for Laptop / Client Preview)**:
   Launch a Cloudflare Quick Tunnel:
   `cloudflared tunnel --url http://localhost:3000`
   Provide the HTTPS `trycloudflare.com` URL so the browser treats the origin as secure and prompts for camera permission.
2. **Localhost SSH Forwarding**:
   If internet tunneling is undesirable, forward the port locally to the laptop:
   `ssh -L 3000:localhost:3000 user@server`
   Then open `http://localhost:3000` on the laptop. Since `localhost` is treated as a secure origin, camera permissions will prompt normally.
