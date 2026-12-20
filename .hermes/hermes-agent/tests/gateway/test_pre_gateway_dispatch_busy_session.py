"""Regression tests ensuring pre_gateway_dispatch runs even when a session is busy."""

import asyncio
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from gateway.config import GatewayConfig, Platform, PlatformConfig
from gateway.platforms.base import BasePlatformAdapter, MessageEvent
from gateway.run import GatewayRunner
from gateway.session import SessionSource, build_session_key


class _DummyAdapter(BasePlatformAdapter):
    async def connect(self) -> bool:
        return True

    async def disconnect(self) -> None:
        return None

    async def send(self, chat_id: str, content: str, reply_to=None, metadata=None):
        return MagicMock(success=True, message_id="m-out")

    async def get_chat_info(self, chat_id: str):
        return {"id": chat_id}


def _make_event(text: str = "follow up") -> MessageEvent:
    return MessageEvent(
        text=text,
        message_id="101",
        source=SessionSource(
            platform=Platform.TELEGRAM,
            user_id="931592129",
            chat_id="-1004325835124",
            thread_id="8",
            user_name="Farchan Deano",
            chat_type="group",
        ),
    )


def _make_runner() -> GatewayRunner:
    runner = object.__new__(GatewayRunner)
    runner.config = GatewayConfig(platforms={Platform.TELEGRAM: PlatformConfig(enabled=True)})
    runner.session_store = MagicMock()
    runner._startup_restore_in_progress = False
    return runner


class BusySessionPreDispatchTests(unittest.IsolatedAsyncioTestCase):
    async def test_skip_hook_intercepts_before_busy_session_handler(self):
        adapter = _DummyAdapter(PlatformConfig(enabled=True), Platform.TELEGRAM)
        runner = _make_runner()
        adapter.gateway_runner = runner
        busy_handler = AsyncMock(return_value=True)
        msg_handler = AsyncMock(return_value=None)
        adapter.set_busy_session_handler(busy_handler)
        adapter.set_message_handler(msg_handler)

        event = _make_event("ABAIKAN MDNYA")
        session_key = build_session_key(
            event.source,
            group_sessions_per_user=True,
            thread_sessions_per_user=False,
        )
        adapter._active_sessions[session_key] = asyncio.Event()
        adapter._session_tasks[session_key] = asyncio.create_task(asyncio.sleep(10))
        try:
            with patch("hermes_cli.lifecycle.invoke_hook", return_value=[{"action": "skip", "reason": "agy"}]):
                await adapter.handle_message(event)
            busy_handler.assert_not_awaited()
            msg_handler.assert_not_awaited()
            self.assertNotIn(session_key, adapter._pending_messages)
        finally:
            task = adapter._session_tasks.pop(session_key, None)
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass

    async def test_allow_hook_runs_once_and_reaches_busy_session_handler(self):
        adapter = _DummyAdapter(PlatformConfig(enabled=True), Platform.TELEGRAM)
        runner = _make_runner()
        adapter.gateway_runner = runner
        busy_handler = AsyncMock(return_value=True)
        adapter.set_busy_session_handler(busy_handler)
        adapter.set_message_handler(AsyncMock(return_value=None))

        event = _make_event("normal hermes msg")
        session_key = build_session_key(
            event.source,
            group_sessions_per_user=True,
            thread_sessions_per_user=False,
        )
        adapter._active_sessions[session_key] = asyncio.Event()
        adapter._session_tasks[session_key] = asyncio.create_task(asyncio.sleep(10))
        hook_calls = 0

        def _fake_hook(name, **kwargs):
            nonlocal hook_calls
            hook_calls += 1
            return []

        try:
            with patch("hermes_cli.lifecycle.invoke_hook", side_effect=_fake_hook):
                await adapter.handle_message(event)
                # Calling _handle_message afterwards must not re-invoke the hook for the same event.
                runner._is_user_authorized = lambda _s: False
                runner._scale_to_zero_note_real_inbound = lambda: None
                await runner._handle_message(event)
            busy_handler.assert_awaited_once()
            self.assertEqual(hook_calls, 1)
        finally:
            task = adapter._session_tasks.pop(session_key, None)
            if task:
                task.cancel()
                try:
                    await task
                except asyncio.CancelledError:
                    pass
