# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""Cron sekali jalan (--no-agent) setelah restart gateway: verifikasi plugin dimuat, lalu arm.
Stdout dikirim ke PO."""
import os
import sys
from pathlib import Path

home = Path(os.environ.get("HERMES_HOME") or Path.home() / ".hermes")
sys.path.insert(0, str(home / "plugins" / "dalang"))

from dlcore import commands  # noqa: E402

txt, ok = commands.postcheck()
print(txt)
