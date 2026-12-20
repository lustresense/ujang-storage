# ETHOL presence listener observations (2026-10-20)

These are observations from one user-provided API capture and public frontend bundle inspection. Re-verify before use; endpoints and auth may change.

## Endpoints in supplied capture

- Courses: `GET /api/kuliah?tahun=2026&semester=1`, returns course records with `nomor` and `jenisSchema`.
- Active session: `GET /api/presensi/aktif-kuliah?kuliah=<id>&jenis_schema=<schema>`, empty array was described as no active session.
- Last session: `GET /api/presensi/terakhir-kuliah?kuliah=<id>&jenis_schema=<schema>`, includes `open` and session `key`.
- Student attendance history: `GET /api/presensi/riwayat?kuliah=<id>&jenis_schema=<schema>&nomor=<student-number>`, returns records including `key`.
- Suggested completion logic: current session `key` is present in student's history. Validate actual response shapes before deployment.

## Public frontend bundle observations

Bundle inspected: `https://ethol.pens.ac.id/assets/index-SJob41S3.js`

- Auth calls include `GET /auth/validasi-token`, `POST /auth/refresh`, `POST /auth/logout`, `GET /auth/config`.
- Frontend refreshes every 12 minutes and on `visibilitychange` when visible.
- Axios interceptor attempts refresh after 401, retries a request once; failed refresh logs out/clears local user state.
- Frontend config includes `XSRF-TOKEN` / `X-XSRF-TOKEN` handling.
- The frontend inspection did not establish refresh-cookie name or refresh-session lifetime. Do not infer these from the 12-minute cadence.

## Safety and limitations

- A token value was included in the uploaded JSON/chat and later returned 401. Do not reuse or reproduce it. Advise logout and fresh login because it was exposed.
- No listener was implemented or verified in this investigation.
- Do not automate attendance submission. Notification-only use should pause on auth failure and stop once the current session key appears in attendance history.
- Do not place a user's credential in this reference or any chat/report.
