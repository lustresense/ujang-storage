# Next.js Static Preview Recovery

Use when a Next.js presentation URL shows a development overlay with errors such as `Cannot find module './<chunk>.js'` from `.next/server/webpack-runtime.js`, especially after builds and dev-server hot reloads overlap.

## Diagnosis

A missing numbered chunk in `.next/server` with a require stack through `webpack-runtime.js`, `_document.js`, or App Router server bundles is consistent with stale or mixed development build artifacts. Confirm through the actual dev-server log; do not infer from the screenshot alone.

## Validated recovery sequence

1. Stop the affected Next.js dev process. Do not kill unrelated tunnels or services.
2. Remove only the project-local `.next` cache.
3. Run the canonical production build:

```bash
rm -rf .next
npm run build
```

4. For a project configured with `output: "export"`, serve `out/` rather than restarting `next dev`:

```bash
npx serve@14.2.6 out -l tcp://127.0.0.1:3000
```

Pin the serving version; avoid floating `latest` in a presentation path.

5. Verify each required route locally:

```bash
for path in dashboard dashboard/bimbingan dashboard/proposal dashboard/reports; do
  curl -fsS -o /dev/null -w "$path %{http_code}\n" "http://127.0.0.1:3000/$path"
done
```

6. Only after local routes return 200, start or retain the tunnel. Verify the public URL for every presentation route too.

## Proof requirements

- Production build exits 0.
- Static origin process is still running.
- Every local presentation route returns HTTP 200.
- Every public presentation route returns HTTP 200.
- Browser page contains no Next.js development overlay.

## Pitfalls

- A tunnel can remain connected while the origin is dead; this produces HTTP 502. Check both processes.
- A previous URL can point to a terminated quick tunnel. Always read back the active hostname.
- `npm run build` passing does not prove a stale dev server is fixed. Serve the newly generated artifact and verify it.
- Do not report a redesign as deployed when only an older static artifact is healthy; runtime recovery and UI implementation are separate gates.
