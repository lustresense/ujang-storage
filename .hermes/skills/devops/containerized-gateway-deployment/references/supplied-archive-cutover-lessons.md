# Supplied archive integration and staged cutover

When the user supplies a versioned ZIP and says to import/connect it, treat that archive as the intended implementation, not optional background material. Inspect its README, entrypoints, tests, bind address, ports, and auth routes; install/run that package on the target host. Do not substitute a legacy portal or patch its route as the main fix unless explicitly requested.

Preserve the old service as rollback. Verify the active tunnel's effective target and public UI/routes before calling the integration live. A local health check or HTTP status alone is not acceptance: compare the public response and login/setup contract against the supplied package. Report tersely; acknowledge corrections directly, then continue execution.

For auth migrations, inspect the exact public route shown by the browser against handler route definitions, including underscore count, but treat that as diagnosis—not a reason to detour from the requested package integration. Verify a real permitted login flow before claiming authentication works; never request, print, or handle owner credentials.