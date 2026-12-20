# WSL Git Push Procedure

Use this when the source checkout lives in WSL but GitHub auth is available only on the VM. Do not modify WSL's persistent credential helper/store.

1. Verify SSH VM→WSL using the configured identity, `BatchMode=yes`, `IdentitiesOnly=yes`, `StrictHostKeyChecking=yes`, and a bounded connect timeout. Run Git commands in WSL, not on a VM shadow checkout.
2. Inspect branch, HEAD, `git status --short --branch`, staged diff, remote target ref (`git ls-remote`), and author identity. Confirm target ancestry. Do not alter `origin` just because it points at a local Windows path; specify the intended GitHub URL directly.
3. To bridge a VM-held `gh auth token`, retrieve it on VM without printing, pass it to the WSL process only over SSH stdin, and read it into a remote shell variable. Never include it in remote command text, argv, URL, files, or logs.
4. Create an askpass script in WSL `/dev/shm` for the one Git invocation; script returns fixed username `x-access-token` and the in-memory token for password prompts. Set `GIT_ASKPASS`, `GIT_TERMINAL_PROMPT=0`, and per-command empty credential helpers. Delete askpass with a shell trap. Do not run `gh auth setup-git` or alter global Git config on WSL.
5. Immediately before push, compare the remote ref to the inspected SHA; push explicit `HEAD:refs/heads/<branch>` without force. If remote moved, stop and inspect; do not retry blindly.
6. Verify the remote SHA using `gh api` on VM or `git ls-remote`. For imports, verify commit parent and excluded paths. Never print token or credential values.

Avoid embedding multiline scripts using shell quoting chains that mangle `$`, quotes, or stdin order. Prefer a clearly delimited remote `bash -s` script with the token and script passed in a deliberately framed way; validate shell stdin semantics before using it, and never retry malformed credential transport with a less secure method.