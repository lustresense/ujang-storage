#!/usr/bin/env python3
"""Entry point wdctl. Dipasang sebagai ~/.local/bin/wdctl dan ~/.hermes/watchdog/wdctl."""
import os
import sys
from pathlib import Path

_HERE = Path(os.path.realpath(__file__)).parent
sys.path.insert(0, str(_HERE))

from wdcore.cli import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
