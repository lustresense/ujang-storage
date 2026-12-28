# Subagent SSH & Remote Supervisor Execution Quirks

## 1. Subagent Remote Scripting via SSH (Double-Quote Expansion Trap)
When child subagents execute bash scripts remotely over SSH, they often attempt heredocs inside double-quoted SSH calls:
```bash
ssh wsl-khatmine "cat > /tmp/patch.py << 'EOF'
...
${variable}
...
EOF"
```
**Failure:** Local bash on VM 111 evaluates `${...}` before the command string is sent to SSH, throwing:
`/usr/bin/bash: line X: bad substitution`

**Correct Pattern:**
Use stdin piping so local bash does not perform expansion on the quoted body:
```bash
cat << 'EOF' | ssh wsl-khatmine 'cat > /tmp/patch.py && python3 /tmp/patch.py'
...
EOF
```
Or pass the script via base64 or encode single-quoted Python one-liners.

## 2. Subagent Local Tool Drift
Subagents frequently attempt to run Hermes local file tools (`search_files`, `read_file`, `write_file`) against remote WSL paths (`/home/user_06/...`), resulting in `Path not found`.
**Remedy:** Every subagent brief for remote repositories must explicitly mandate:
- All commands MUST run via `ssh <host>`.
- Project files DO NOT exist on the local filesystem.
- Do not call local filesystem tools on remote paths.

## 3. Nested SSH Wrapping in Supervisor Runners
When a supervisor or runner (such as Dalang's `dlcore/runner.py`) automatically prepends an SSH prefix to commands, lease acceptance commands must NOT include the `ssh` command itself.
If an acceptance command is defined as `ssh wsl-khatmine 'npx vitest ...'`, the runner will execute `ssh wsl-khatmine "ssh wsl-khatmine 'npx vitest ...'"`, which fails because the remote host cannot resolve its own alias.
The runner must detect if `cmd.strip().startswith("ssh ")` to bypass prefixing, or acceptance commands must strictly be remote commands (`cd ... && npx vitest ...`).
