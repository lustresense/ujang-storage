# Remote auth flow debugging and acceptance

Use for first-claim/password setup or login portals protecting a tunneled web app/editor.

## Authority and reference implementation

- Inspect the exact live reference the owner names, on its actual host. Do not infer its behavior from a similarly named checkout, memory, or a different host.
- Keep reference inspection read-only. Identify live process, deployed artifact, relevant route handlers, and session/password state model before adapting it.
- If corrected about host or workflow, pivot immediately; do not keep investigating the wrong host.

## End-to-end acceptance

Test this state machine: no credential → setup form → server-side validation → atomic credential persistence → session cookie → protected upstream; then refresh, logout, and re-login.

- Compare UI constraints with server validation, including minimum length and confirmation matching.
- Submit to the exact action URL with browser-equivalent Origin, Host, forwarded headers, content type, and form body. Record status, response, redirect, and Set-Cookie.
- Test the exact public hostname through the tunnel as well as localhost. A GET 200 is not proof of login acceptance.
- Confirm credential storage exists without reading or exposing its contents. Don't claim success until the POST and authenticated session are observed.
- Never submit a test password to an empty production first-claim state. Use isolated temporary state, or an invalid too-short input guaranteed to be rejected before writing state.
- After edit, verify the running process serves the new file/artifact, restart only that service, and repeat the exact failing request. Task-manager state is not proof that a listener is healthy.

## Common failure signatures

- Form enforces 6 but handler enforces 12: POST returns validation error; reload appears to repeat setup.
- Origin string equality is too strict: browser-serialized trailing slash/port can produce 403. Reproduce exact headers, parse/normalize the URL components, retain a strict same-origin allow rule, then repeat the exact POST.
- Source fixed but live POST unchanged: stale process/artifact. Check command line/file identity and restart the right process.
- Tunnel 502 after restart: local portal listener is missing even if tunnel task says Running. Restore listener and test both local/public paths.
- Keep status concise. Don't tell owner to retry until the live submission route returns the expected result.

## 9Router reference inspection notes

On VM111, the live 9Router process is the user service `9router.service` (port 20128); deployed app was under `/home/agentops/.local/lib/node_modules/9router/app`. Its login UI queries `/api/auth/status`, uses `hasPassword` and `authMode`, submits password to `/api/auth/login`, handles `mustChangePassword`, and provides logout. Use this as behavioral evidence, not as proof that another application's authentication internals are identical. Never inspect or disclose tokens, auth DB contents, or secret files.
