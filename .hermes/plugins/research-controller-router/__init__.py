"""Hermes ingress-only router for autonomous research commands.

This plugin never polls Telegram and never sends Telegram API requests. Hermes
remains the sole Telegram consumer; this hook forwards only matching command
messages to the loopback controller service.
"""
from __future__ import annotations

import json
import logging
import urllib.error
import urllib.request
from typing import Any

logger = logging.getLogger(__name__)
_ENDPOINT = "http://127.0.0.1:8765/v1/inbound"
_PREFIXES = ("/riset", "/research")


def _platform_name(event: Any) -> str:
    source = getattr(event, "source", None)
    platform = getattr(source, "platform", None)
    return str(getattr(platform, "value", platform) or "").lower()


def _matches(event: Any) -> bool:
    if _platform_name(event) != "telegram":
        return False
    text = str(getattr(event, "text", "") or "").strip().lower()
    if not text:
        return False
    first = text.split(None, 1)[0].split("@", 1)[0]
    return first in _PREFIXES


def _payload(event: Any) -> dict[str, Any]:
    source = getattr(event, "source", None)
    return {
        "text": str(getattr(event, "text", "") or ""),
        "chat_id": getattr(source, "chat_id", None),
        "user_id": getattr(source, "user_id", None),
        "platform": _platform_name(event),
        "message_id": getattr(event, "message_id", None),
    }


def _forward(payload: dict[str, Any]) -> dict[str, Any]:
    request = urllib.request.Request(
        _ENDPOINT,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=5) as response:
        if response.status != 200:
            raise RuntimeError(f"controller status {response.status}")
        return json.loads(response.read().decode("utf-8"))


def _on_pre_gateway_dispatch(*, event: Any, **_: Any) -> dict[str, str]:
    if not _matches(event):
        return {"action": "allow"}
    try:
        result = _forward(_payload(event))
        if result.get("status") in {"QUEUED", "OK"} or "jobs" in result or "job_id" in result:
            return {"action": "skip", "reason": "research-controller accepted command"}
        logger.warning("research controller rejected command: %s", result)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError, RuntimeError) as exc:
        logger.warning("research controller unavailable; leaving command to Hermes: %s", exc)
    return {"action": "allow"}


def register(ctx: Any) -> None:
    ctx.register_hook("pre_gateway_dispatch", _on_pre_gateway_dispatch)


__all__ = ["register", "_on_pre_gateway_dispatch", "_matches", "_forward"]
