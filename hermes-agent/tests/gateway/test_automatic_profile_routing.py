"""Focused tests for the explicit profile-aware orchestration command path."""

from pathlib import Path
from unittest.mock import patch

try:
    import pytest
except ImportError:
    pytest = None

from gateway.config import GatewayConfig, Platform
from gateway.profile_routing import (
    OrchestrationRequest,
    ProfileRoute,
    ProfileRouteRejected,
    parse_orchestration_request,
    should_auto_route_to_orchestrator,
)
from gateway.platforms.base import MessageEvent
from gateway.run import GatewayRunner
from gateway.session import SessionSource, build_session_key


def _source(*, profile=None) -> SessionSource:
    return SessionSource(
        platform=Platform.TELEGRAM,
        chat_id="chat-1",
        chat_type="dm",
        user_id="user-1",
        profile=profile,
    )


def _runner(*routes) -> GatewayRunner:
    runner = GatewayRunner.__new__(GatewayRunner)
    runner.config = GatewayConfig(
        multiplex_profiles=True,
        profile_routes=list(routes),
    )
    return runner


def test_parse_explicit_orchestration_command():
    assert parse_orchestration_request("/route plan and execute the release") == (
        OrchestrationRequest(prompt="plan and execute the release")
    )
    assert parse_orchestration_request("/orchestrate do the multi-step task") == (
        OrchestrationRequest(prompt="do the multi-step task")
    )
    assert parse_orchestration_request("/pa investigate this") == (
        OrchestrationRequest(prompt="investigate this")
    )
    assert parse_orchestration_request("ordinary daily chat") is None
    assert parse_orchestration_request("/route") is None


def test_default_lane_can_validate_goal_route_without_running_it():
    runner = _runner(
        ProfileRoute(
            name="telegram-orchestration",
            platform="telegram",
            profile="paorchestrator",
            chat_id="chat-1",
        )
    )
    source = _source()

    with patch(
        "gateway.run._multiplex_profile_homes",
        return_value=[
            ("default", Path("/profiles/default")),
            ("paorchestrator", Path("/profiles/paorchestrator")),
        ],
    ):
        assert runner._profile_name_for_source(source) == "paorchestrator"


def test_route_command_acknowledges_limitation_without_second_run():
    runner = _runner()
    event = MessageEvent(text="/route plan the release", source=_source())

    with patch(
        "gateway.run._multiplex_profile_homes",
        return_value=[
            ("default", Path("/profiles/default")),
            ("paorchestrator", Path("/profiles/paorchestrator")),
        ],
    ):
        response = runner._handle_route_command(event)

    assert "automatic cross-profile handoff is not available" in response
    assert event.text == "/route plan the release"
    assert event.source.profile is None


def test_route_command_rejects_unserved_profile_without_running():
    runner = _runner()
    event = MessageEvent(text="/route plan the release", source=_source())

    with patch(
        "gateway.run._multiplex_profile_homes",
        return_value=[("default", Path("/profiles/default"))],
    ):
        response = runner._handle_route_command(event)

    assert "is not served" in response
    assert "No orchestration run was started" in response


def test_route_command_is_registered_with_aliases():
    from hermes_cli.commands import resolve_command

    definition = resolve_command("orchestrate")
    assert definition is not None
    assert definition.name == "route"
    assert resolve_command("pa").name == "route"


def test_routed_profile_has_distinct_session_key():
    default_source = _source()
    orchestration_source = _source(profile="paorchestrator")

    assert build_session_key(default_source) == "agent:main:telegram:dm:chat-1"
    assert build_session_key(orchestration_source, profile=orchestration_source.profile) == (
        "agent:paorchestrator:telegram:dm:chat-1"
    )
    assert build_session_key(default_source) != build_session_key(
        orchestration_source, profile=orchestration_source.profile
    )


def test_unserved_orchestration_route_fails_closed():
    runner = _runner(
        ProfileRoute(
            name="telegram-orchestration",
            platform="telegram",
            profile="paorchestrator",
            chat_id="chat-1",
        )
    )

    with patch(
        "gateway.run._multiplex_profile_homes",
        return_value=[("default", Path("/profiles/default"))],
    ), pytest.raises(ProfileRouteRejected):
        runner._profile_name_for_source(_source())


def test_should_auto_route_to_orchestrator_matches():
    positive_prompts = [
        "PA",
        "pa",
        "Tolong review PA saya",
        "lanjutin PA",
        "lanjut pa",
        "tugas akhir",
        "skripsi",
        "tesis",
        "Sketchbook Universe",
        "sketchbook-universe",
        "/goal build multi-agent pipeline",
        "project berat",
        "proyek berat",
    ]
    for prompt in positive_prompts:
        assert should_auto_route_to_orchestrator(prompt) is True, f"Failed for positive: {prompt}"


def test_should_auto_route_to_orchestrator_does_not_overmatch():
    negative_prompts = [
        "apa kabar",
        "kapan berangkat",
        "pagi semua",
        "cepat sekali",
        "siap komandan",
        "bikin kopi",
        "tolong implement feature kecil",
        "halo selamat pagi",
        "",
        "   ",
    ]
    for prompt in negative_prompts:
        assert should_auto_route_to_orchestrator(prompt) is False, f"Overmatched for negative: {prompt}"

