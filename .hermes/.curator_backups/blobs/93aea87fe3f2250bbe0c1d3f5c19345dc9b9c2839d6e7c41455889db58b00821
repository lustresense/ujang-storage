---
name: operational-workflow-documentation
description: Use when documenting an agent's operational workflow.
version: 0.1.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [workflow, operations, documentation, runtime-inventory]
    related_skills: [project-documentation, hermes-agent, project-context-management]
---

# Operational Workflow Documentation

Use when asked to document how an AI assistant, agent, bot, or automation environment works: behavior rules, native runtime, custom extensions, project context, automations, and safety boundaries.

## Workflow

1. **Define scope from the request.** Document the named system; avoid broad audits or unrelated remediation. If artifact location is unspecified, choose a sensible user-accessible path and report it.
2. **Inspect live sources.** Read behavior/policy files and active profile config; inventory plugins, custom skills, hooks, scripts, and scheduler state using actual runtime interfaces. Inspect relevant runbooks. Do not infer active status from directory listing alone.
3. **Separate evidence classes.** Mark claims verified, inferred, or unknown. Use config and command output for current state; memory/session history are pointers only. Never copy secrets into the document.
4. **Map the layers.** Explain: behavior/instruction hierarchy; native runtime facilities (sessions, memory, tools, delegation, MCP, gateway); user-specific custom plugins/skills; project-context storage/update rules; active vs paused/completed automations; task lifecycle/verification/reporting; host boundaries/security; key paths/runbooks.
5. **Label state precisely.** Use `active/enabled`, `paused`, `completed`, `broken`, and `unknown` only with evidence. A broken symlink proves the target is absent, not why or whether the feature was retired. Cron count does not mean every job is active.
6. **Keep it navigable.** Use headings, concise tables, exact paths/commands where useful. Avoid dumping every script, old cron entry, or config detail unless operationally relevant. Separate inventory from recommendations/findings.
7. **Verify delivery.** Confirm file write. If user asks to receive/show the document, attach it when supported (Telegram: `MEDIA:/absolute/path/file.md`). A path-only answer is not delivery. Include a short summary and verified caveats.

## Pitfalls

- Do not claim inspection of SOUL/config/plugin state based only on prompt summary or memory.
- Do not call something user-custom just because it is non-core; distinguish bundled, installed, and user-authored where evidence permits.
- Do not infer profile-routing or feature status from a dangling symlink alone.
- Do not turn documentation into unrequested cleanup or repair.
- Do not end with a long recap instead of attaching the requested artifact.
- Trace actual entry points and scripts before assigning workflow ownership.

## Deliverable checklist

- [ ] Scope matches request.
- [ ] Current-state claims come from inspected runtime evidence.
- [ ] Native and custom layers are clearly distinguished.
- [ ] Enabled and inactive automation are not conflated.
- [ ] Secrets omitted.
- [ ] File written and delivery verified.
- [ ] File attached when requested and supported.

## Related skills

- `project-documentation` for project CHANGELOG/PRD/SPEC conventions.
- `project-context-management` for INDEX/NOW and project continuity.
- `hermes-agent` for configuring or troubleshooting Hermes itself.
