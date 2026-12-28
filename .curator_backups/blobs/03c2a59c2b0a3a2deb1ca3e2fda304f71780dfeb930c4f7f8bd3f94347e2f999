# Next.js Preview Recovery Recipe

Use when a remote Next.js preview shows a generated-chunk error such as
`Cannot find module './948.js'` from `.next/server/webpack-runtime.js`.

```bash
# stop the stale dev server first
rm -rf .next
npm run build
# if next.config uses output: export:
npx serve@14.2.6 out -l tcp://127.0.0.1:3000
```

Verify the exact affected route locally and through the tunnel with `curl` and
check both the origin listener and tunnel process. A tunnel can stay alive
while its origin has died, producing 502 responses.