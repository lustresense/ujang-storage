# Milestone Reporting & Chat Export Protocol

## Overview
Protocol for reporting progress on project milestones and exporting conversational transcripts.

## Triggers
- Completion of a turn, wave, or workstream resulting in a Git commit.
- User requests an export of the conversation for a specific milestone.

## Requirements

### 1. Dual-Part Reporting
Every milestone completion report delivered to the chat must contain:
1. **Concise Technical Status**:
   - What changed, files affected, commit SHA.
   - Build, unit test, and verification results.
   - Active branch and remote status.
2. **Milestone Verbatim Transcript**:
   - Verbatim excerpt of the interaction between User and Agent.
   - Strictly bounded to the scope of that specific milestone (from triggering prompt to completion commit).
   - Do NOT include the full historical session transcript.

### 2. User Privacy & Anonymization
- Always sanitize the user's personal name (e.g. replace real names with `User`).
- Never leak credentials, bearer tokens, or sensitive endpoint configurations in exported markdown or reports.

### 3. File Deliverables
- When generating an export artifact:
  - Save file to `~/.hermes/cache/exports/<project>-verbatim-chat-<commit-sha>.md`.
  - Deliver via standard `MEDIA:/path/to/file.md` format.
  - Keep the root `$HOME` clean per workspace hygiene rules.
