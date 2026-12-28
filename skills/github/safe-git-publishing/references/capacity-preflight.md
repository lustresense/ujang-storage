# Capacity preflight for full-tree backup pushes

Before staging or copying a large source tree:

1. Read `df -h` for the destination filesystem and measure exact included source size (`du` or an `os.walk` size sum), respecting the user's exclusions.
2. Estimate temporary copy, Git pack/object growth, existing checkout, and LFS payload needs. A push is not inherently a one-command, zero-space operation: the remote checkout, pack generation, and LFS staging may need local disk.
3. Avoid making a second full copy if its estimated size would materially reduce free space or risk filesystem exhaustion. Do not use `rsync --delete` against any path except a newly created, clearly scoped staging directory.
4. Prefer an established backup/export workflow or a no-duplicate staging method only after verifying it preserves remote branch history and applies all exclusions. If no reliable route is verified, stop before mutation and report source size, free space, and required capacity. Never describe a failed attempt as published.
5. After publication, compare the remote ref SHA with the intended commit SHA; report actual result.

Inventory requests are separate from push authorization. “All VM storage” means inspect the whole filesystem (for example `du -xah / | sort -hr` plus `df -h /`), not just the current user or one application directory. Clearly separate disk-accounting totals (`df`) from visible directory totals (`du`), and state unexplained differences rather than implying they are measured directory contents.

For this user, list sizes largest-first, answer push completion plainly, and do not narrate work unless needed.