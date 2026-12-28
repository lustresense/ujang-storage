# Git Authentication & Least Privilege for AI Coding Agents

Guidelines for configuring safe, scoped Git access when AI coding agents need to push or pull from remote repositories without exposing the user's broader account.

---

## 1. Threat Model: Why Classic PATs Are High Risk for Agents

AI agents possess terminal and file-reading capabilities (`terminal`, `read_file`, code execution). If a user configures a **Classic Personal Access Token** with broad `repo` scopes:
- The token provides full read/write access to **all** private and public repositories under that account.
- Any leak, transcript exposure, or prompt-injection incident has an unbounded blast radius across the user's entire GitHub footprint.

---

## 2. Least-Privilege Authentication Hierarchy

Prioritize scoped credentials that strictly isolate the agent to the target repository:

### Tier 1: SSH Deploy Keys (Strongest Isolation)
- Configured directly inside repository settings: **Repo → Settings → Deploy Keys → Add deploy key** (with *Allow write access* checked).
- **Blast Radius:** Strictly bounded to that single repository. The key cannot list other repos, access user profile data, touch billing, or perform account-level actions.

### Tier 2: Fine-Grained Personal Access Tokens (Beta)
- Configured via **GitHub Settings → Developer Settings → Personal access tokens (beta)**.
- Scoped to:
  1. **Repository access:** "Only select repositories" → select exclusively the target repo.
  2. **Repository permissions:** "Contents: Read and write".
  3. Short expiration window (e.g. 30–60 days).

---

## 3. The Fine-Grained PAT 403 Write Pitfall

### Symptom
When pushing to a remote repository with a newly created fine-grained PAT:
```text
remote: Permission to <owner>/<repo>.git denied to <owner>.
fatal: unable to access 'https://github.com/<owner>/<repo>.git/': The requested URL returned error: 403
```
Or via REST API:
```json
{"message": "Resource not accessible by personal access token", "status": "403"}
```
Clone and pull operations succeed without error, but branch creation, commit pushes, or reference updates are rejected.

### Root Cause
When creating a fine-grained token on GitHub, selecting the repository does **not** automatically grant write access. All repository permissions default to **"No access"** or **"Read-only"**.

### Resolution
1. Navigate to **GitHub Settings → Developer Settings → Personal access tokens (beta)**.
2. Open the relevant token.
3. Scroll to **Repository permissions → Contents**.
4. Change the dropdown from *Read-only* to **Read and write**.
5. Click **Save changes** at the bottom of the page.
