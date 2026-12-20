# Multi-Service Acceptance Evidence Matrix

Use this as a compact run sheet. Record actual command output or message IDs, not assumptions.

| Gate | Required evidence | PASS condition |
|---|---|---|
| Existing consumer | Gateway process/source/config inspection | Hermes is the only inbound Telegram consumer |
| Controller transport | Source scan + process inspection | No `getUpdates`, polling loop, or bot-token inbound consumer |
| Durable service | `loginctl show-user <user> -p Linger`; `systemctl --user status`; health curl | `Linger=yes`, unit active/enabled, health HTTP 200 |
| Research command | Real Telegram message `/riset cepat <topic>` | Message enters controller; no normal Hermes answer |
| Cardinality | SQLite query by inbound message identity | Exactly one job row |
| Processing | Job status/events/task rows | Job reaches processing and terminal state |
| Notification | Telegram message ID/text/time | Controller notification returns to same chat |
| Normal chat | Real ordinary Telegram message | Hermes answers normally |
| Duplicate consumer | `pgrep`, listener/process/source scan, update behavior | One consumer; no duplicate update handling |
| Post-test health | Gateway + controller status/health | Both remain healthy |
| Quota recovery | Deterministic test log | `WAITING_CAPACITY` → restart → resume pending only |
| Crash recovery | Deterministic test log + row counts | No duplicate source/claim/evidence |

## Reporting Rule

Do not output `AUTONOMOUS RESEARCH STACK READY` unless every row is PASS. Local unit tests, a successful service restart, or a worker claim is not a substitute for the real Telegram gates.
