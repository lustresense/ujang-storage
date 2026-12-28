# Daily Assistant gateway preflight (NOT permission to restart)

Live config remains unchanged. Candidate validated via `hermes config set` in isolated HERMES_HOME: `/tmp/da-gateway-validation-9y67q3bw/config.yaml`.

## Scope
- Only add platforms.telegram.extra.group_topics bindings for existing group -1004421355449 topics 5/6/7.
- Only Topic5 free_response_topics exemption. No global require_mention change. Topic5 loads daily-assistant.
- TELEGRAM_ALLOWED_USERS verified Owner931592129 only. No wildcard/group-wide authorization added.
- No new Topic; no cron creation/activation.

## Evidence
- Installed adapter supports group_topics and free_response_topics.
- Isolated config CLI and YAML parsing successful; load_gateway_config reads extras.
- Installed source test test_free_response_topic_messages_are_dispatched_not_observed called directly and passed.
- pytest unavailable; full gateway pytest tests not run.
- Outbound TEST message11 returned correct chat/thread6 and forum_topic_created.name=Daily Briefing. This outbound test does not prove inbound.

## Before restart (requires fresh Owner approval)
1. Check native delegate_task list and background process list; no other Telegram work may be interrupted. Record service MainPID, active sessions without content.
2. Hash live config; compare expected baseline. Save fresh rollback copy preserving mode600.
3. Apply only two validated keys using hermes config set; parse/validate loaded extras without printing credentials.
4. Arrange restart through an independent approved local supervisor/outside current gateway process, not an in-process direct restart that kills its own command.
5. Verify service active/new PID, Telegram connection logs without secrets; if failed restore backup config and restart via same independent path.
6. Owner sends one no-mention TEST in Topic5. Verify one inbound dispatch/reply, correct skill and owner. Check-in cross-session acceptance still required.

## Rollback
- Original config: `/home/agentops/.hermes/state/remediation-backup-20261026/config.yaml` SHA256 c18c5bbcb6368b728a5c37b63d78bcd12ba6a20a2768cfffbbeeec58b35a53fc.
- Restore config preserving owner/mode, restart only after approved operation, verify service.
- All Daily Assistant jobs remain absent. Existing autopush and Duplicacy schedules untouched.

Current status: Owner explicitly approved apply+restart ('yaudah sikat'). Both approved config keys applied through hermes config set, parsed by load_gateway_config; unrelated configuration unchanged. Fresh backup config.pre-approved-routing.yaml. Gateway still PID558839. Terminal safety explicitly refused invoking restart from within gateway (SIGTERM would kill child); no bypass attempted. Owner /restart required to reload installed patch. Daily Assistant cron remains absent.
