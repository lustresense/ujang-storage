"""
Gateway Event Hook: session-registry
Automatically reconciles ~/.hermes/project-notes/INDEX.md on lifecycle events.
"""

import sys
import asyncio
from pathlib import Path

# Add scripts directory to sys.path
SCRIPTS_DIR = Path.home() / ".hermes" / "scripts"
if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

try:
    import session_registry_manager
except ImportError:
    session_registry_manager = None


async def handle(event_type: str, context: dict):
    """
    Handle lifecycle events asynchronously.
    Catches all exceptions so the gateway pipeline is never blocked or disrupted.
    """
    if not session_registry_manager:
        return

    try:
        # Run sync in thread executor to avoid blocking the event loop with file/db I/O
        await asyncio.to_thread(session_registry_manager.sync_registry)
    except Exception as e:
        print(f"[session-registry hook] Error during sync on {event_type}: {e}", file=sys.stderr, flush=True)
