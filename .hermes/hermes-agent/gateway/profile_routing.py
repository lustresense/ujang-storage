"""Profile-based routing for the gateway with hierarchical matching.

Allows a single Hermes instance to route specific Discord guilds/channels/threads
to different profiles — each with their own model, tools, memory, and persona.

Matching priority (most specific first):
  1. platform + chat_id + thread_id (exact thread)  — specificity 14
  2. platform + chat_id (channel route)             — specificity 6
  3. platform + guild_id (guild/server route)       — specificity 2
  4. No match                                       → default profile

Parent-chain matching:
For Discord threads and forum posts, ``parent_chat_id`` carries the
direct parent (the channel for a thread, the forum channel for a post).
Routes keyed on a channel match both direct messages and messages in
any thread/post whose parent is that channel.

Configuration (config.yaml):

    gateway:
      profile_routes:
        - name: server-default
          platform: discord
          guild_id: "YOUR_GUILD_ID"
          profile: server-profile

        - name: special-channel
          platform: discord
          guild_id: "YOUR_GUILD_ID"
          chat_id: "YOUR_CHANNEL_ID"
          profile: channel-profile

        - name: thread-route
          platform: discord
          chat_id: "YOUR_CHANNEL_ID"
          thread_id: "YOUR_THREAD_ID"
          profile: thread-profile
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class ProfileRouteRejected(RuntimeError):
    """An explicit route matched a profile this gateway does not serve."""


@dataclass(frozen=True)
class ProfileRoute:
    """A single routing rule that maps a platform scope to a profile."""

    name: str
    platform: str
    profile: str
    guild_id: Optional[str] = None
    chat_id: Optional[str] = None
    thread_id: Optional[str] = None
    enabled: bool = True

    @property
    def specificity(self) -> int:
        """Higher value = more specific match."""
        s = 0
        if self.guild_id:
            s += 2
        if self.chat_id:
            s += 4
        if self.thread_id:
            s += 8
        return s

    def matches(
        self,
        platform: str,
        guild_id: Optional[str] = None,
        chat_id: Optional[str] = None,
        thread_id: Optional[str] = None,
        parent_chat_id: Optional[str] = None,
    ) -> bool:
        """Return True if this route matches the given source fields."""
        if not self.enabled:
            return False
        if self.platform != platform:
            return False
        if self.thread_id and self.thread_id != thread_id:
            return False
        if self.chat_id and self.chat_id != chat_id and self.chat_id != parent_chat_id:
            return False
        if self.guild_id and self.guild_id != guild_id:
            return False
        return True


def parse_profile_routes(raw: Optional[List[Dict[str, Any]]]) -> List[ProfileRoute]:
    """Parse profile_routes from config.yaml into specificity order."""
    if not raw:
        return []
    routes: List[ProfileRoute] = []
    for entry in raw:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name", "")
        platform = entry.get("platform", "")
        profile = entry.get("profile", "")
        if not platform or not profile:
            logger.warning("Skipping profile route %s: missing platform or profile", name)
            continue
        try:
            from hermes_cli.profiles import normalize_profile_name, validate_profile_name
            profile = normalize_profile_name(profile)
            validate_profile_name(profile)
        except (ValueError, ImportError):
            logger.warning("Skipping profile route %s: invalid profile name %r", name, profile)
            continue
        routes.append(
            ProfileRoute(
                name=name,
                platform=platform,
                profile=profile,
                guild_id=entry.get("guild_id"),
                chat_id=entry.get("chat_id"),
                thread_id=entry.get("thread_id"),
                enabled=entry.get("enabled", True),
            )
        )
    routes.sort(key=lambda r: r.specificity, reverse=True)
    logger.debug("Loaded %d profile routes (most-specific-first)", len(routes))
    return routes


def match_profile_route(
    routes: List[ProfileRoute],
    platform: str,
    guild_id: Optional[str] = None,
    chat_id: Optional[str] = None,
    thread_id: Optional[str] = None,
    parent_chat_id: Optional[str] = None,
) -> Optional[ProfileRoute]:
    """Return the best-matching route, or None for no match."""
    for route in routes:
        if route.matches(
            platform,
            guild_id=guild_id,
            chat_id=chat_id,
            thread_id=thread_id,
            parent_chat_id=parent_chat_id,
        ):
            return route
    return None


# Explicit orchestration commands remain available as a deterministic override.
# Automatic prompt routing below intentionally avoids a second model call.
_ORCHESTRATION_COMMAND_RE = re.compile(
    r"^/(?:route|orchestrate|pa)\b(?:\s+(.*))?$",
    re.IGNORECASE | re.DOTALL,
)


@dataclass(frozen=True)
class OrchestrationRequest:
    """One explicit request to run a prompt in the orchestration profile."""

    prompt: str
    profile: str = "paorchestrator"


def parse_orchestration_request(text: str) -> Optional[OrchestrationRequest]:
    """Parse an explicit orchestration request, or return None."""
    if not isinstance(text, str):
        return None
    match = _ORCHESTRATION_COMMAND_RE.match(text.strip())
    if not match:
        return None
    prompt = (match.group(1) or "").strip()
    if not prompt:
        return None
    return OrchestrationRequest(prompt=prompt)


# Conservative, deterministic routing signals.  This deliberately avoids a
# second LLM classification call: doing that at ingress would add latency and
# could execute a user prompt twice.  Strong domain markers route immediately;
# generic implementation markers need a second independent signal.
_AUTO_ROUTE_STRONG = (
    "sketchbook universe",
    "sketchbook-universe",
    "sketchbook",
    "kaplay",
    "mediapipe",
    "hitl",
    "momo",
    "lanjut pa",
    "lanjutin pa",
    "bahas pa",
    "proyek pa",
    "project pa",
    "tugas akhir",
    "skripsi",
    "tesis",
    "/goal",
    "kanban",
    "project berat",
    "proyek berat",
    "orchestrator",
    "orkestrator",
)
_AUTO_ROUTE_WORK = (
    "implement",
    "build",
    "bikin",
    "buatkan",
    "debug",
    "deploy",
    "refactor",
    "integrat",
    "migrat",
    "codebase",
    "repository",
    "repo ",
    "source code",
    "browser qa",
    "run test",
    "test suite",
)
_AUTO_ROUTE_COMPLEX = (
    "multi-step",
    "multistep",
    "end-to-end",
    "dari awal sampai",
    "dari ... sampai",
    "beberapa file",
    "multiple files",
    "full stack",
    "arsitektur",
    "architecture",
    "production",
    "terus verifikasi",
    "dan verifikasi",
    "plan dan eksekusi",
)


def should_auto_route_to_orchestrator(text: str) -> bool:
    """Return whether a default-lane prompt clearly needs orchestration.

    This is intentionally a high-confidence heuristic, not semantic truth. It
    keeps ordinary conversation in ``default`` while routing explicit ``/goal``
    and PA/domain work to ``paorchestrator`` without another model request.
    """
    if not isinstance(text, str):
        return False
    normalized = " ".join(text.casefold().split())
    if not normalized:
        return False
    if re.search(r"\bpa\b", normalized):
        return True
    if any(signal in normalized for signal in _AUTO_ROUTE_STRONG):
        return True
    work_hits = sum(signal in normalized for signal in _AUTO_ROUTE_WORK)
    complex_hits = sum(signal in normalized for signal in _AUTO_ROUTE_COMPLEX)
    return work_hits >= 2 or (work_hits >= 1 and complex_hits >= 1)
