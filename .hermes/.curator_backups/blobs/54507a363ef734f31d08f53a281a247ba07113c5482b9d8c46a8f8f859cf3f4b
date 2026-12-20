# Telegram Forum Topic Guarding

Guidelines for enforcing strict project scope per Telegram forum topic / thread in supergroups.

## Background
In Telegram supergroups with forum topics enabled, each thread is assigned a specific project (e.g. Topic 8 for Khatmine, Topic 2 for PA, Topic 5 for Daily Assistant). When switching contexts, users frequently paste handoff notes, session IDs, or prompts from another project into the wrong thread.

## Preflight Scope Guard
1. Identify current thread topic mapping from `INDEX.md` or `session_registry_manager.py` / `TOPIC_CONFIG_MAP`.
2. Inspect inbound user prompt for foreign project markers or copy-pasted session handoffs.
3. If off-topic prompt detected, immediately alert user of the topic mismatch before executing tools.
