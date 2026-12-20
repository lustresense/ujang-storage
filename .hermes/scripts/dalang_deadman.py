#!/usr/bin/env python3
# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Dead-man switch: dijalankan DI LUAR Hermes (crontab sistem / systemd timer) tiap 5 menit.
Bila tick dalang berhenti, kirim peringatan lewat `hermes send` (tanpa gateway, tanpa LLM)."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
sys.path.insert(0, str(home / "plugins" / "dalang"))

from dlcore import policy, tick  # noqa: E402

msg, send = tick.deadman()
if send and msg:
    target = policy.load_config().get("notify", {}).get("po_target", "telegram")
    from dlhermes import hpy  # noqa: E402
    argv = hpy.configured_argv() or [shutil.which("hermes") or str(Path.home() / ".local" / "bin" / "hermes")]
    try:
        subprocess.run(argv + ["send", "--to", target, msg], timeout=60, stdin=subprocess.DEVNULL)
    except Exception as e:  # tetap tulis ke stderr agar terlihat di log cron/systemd
        print(f"deadman send gagal: {e!r}: {msg}", file=sys.stderr)
        sys.exit(1)
