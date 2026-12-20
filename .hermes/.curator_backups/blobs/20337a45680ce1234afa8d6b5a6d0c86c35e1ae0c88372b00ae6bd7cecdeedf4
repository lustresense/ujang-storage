# Gateway setup review notes

The npm package install and the gateway runtime are separate states. Always verify both the launcher and the actual server process.

For npm-packaged Next.js gateways, a non-TTY/background launch may print a network-exposure warning and `Exiting...` without leaving a listener. Inspect the package's standalone entrypoint and run it directly with an explicit data directory, explicit host/port, and a bounded Node heap. Verify the HTTP status, redirect target, listener, process RSS, and logs.

For a fresh 9router data directory, the dashboard default password is `123456`, but remote login can intentionally reject the default with HTTP 403 until a custom password is configured. Use an `INITIAL_PASSWORD` environment variable at process start or perform the password change from localhost. Never claim a password was set unless the exact write/readback or login test proves it.

User prefers concise, action-first progress: report what was checked, what changed, and the verified blocker/result. Do not ask for provider credentials before installing the self-hosted gateway when the user explicitly wants installation first; defer OAuth/API-key setup until the service is reachable.
