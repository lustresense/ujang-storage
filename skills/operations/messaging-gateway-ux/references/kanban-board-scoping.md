# Kanban board scoping in messaging gateways

Kanban task IDs are board-local. A valid card can return `no such task` in Telegram when `/kanban` resolves against another active board.

## Diagnose

1. Inspect the active board and list all boards.
2. Query the suspected card with an explicit board selector.
3. If found, inspect parent/child dependencies and status; a parent planning card marked Done may only mean decomposition completed.
4. Report implementation status from child and reconciliation cards, not from the planning parent alone.

## Fix messaging visibility

- Prefer `/kanban --board <slug> show <task-id>` in user instructions.
- For a project-dedicated conversation, switching the active board is acceptable only after checking impact on unrelated workflows.
- Subscribe the exact originating platform, chat ID, and thread/topic ID to the campaign and relevant child/reconciliation cards.
- Use `notify+wake` when the user expects both passive task events and an agent response with board context.
- Read subscriptions back after mutation; topic-less and topic-specific subscriptions can coexist and cause duplicate notifications.

## Verification

- Explicit-board lookup returns the card.
- The Telegram topic receives subsequent task terminal events.
- Open child cards are enumerated and their dependency blockers are visible.
- Reports distinguish `planning/decomposition complete` from `implementation complete`.
