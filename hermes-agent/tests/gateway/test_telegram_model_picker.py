"""Tests for Telegram model picker thread fallback."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from gateway.config import PlatformConfig
from plugins.platforms.telegram.adapter import TelegramAdapter


def _make_adapter():
    adapter = TelegramAdapter(PlatformConfig(enabled=True, token="test-token"))
    adapter._bot = AsyncMock()
    adapter._app = MagicMock()
    return adapter


class TestTelegramModelPicker:
    def test_parse_auto_orchestration_signals(self):
        from gateway.profile_routing import should_auto_route_to_orchestrator

        assert should_auto_route_to_orchestrator("/goal finish the implementation")
        assert should_auto_route_to_orchestrator("lanjut PA di Sketchbook Universe")
        assert should_auto_route_to_orchestrator("build and deploy the service")
        assert should_auto_route_to_orchestrator("what is the weather today") is False

    @pytest.mark.asyncio
    async def test_send_model_picker_escapes_dynamic_provider_label(self):
        adapter = _make_adapter()
        sent = {}

        async def mock_send_message(**kwargs):
            sent.update(kwargs)
            return SimpleNamespace(message_id=101)

        adapter._bot.send_message = AsyncMock(side_effect=mock_send_message)

        result = await adapter.send_model_picker(
            chat_id="12345",
            providers=[
                {"slug": "provider_one", "name": "Provider One", "total_models": 1, "is_current": True}
            ],
            current_model="model_1",
            current_provider="provider_one",
            session_key="s",
            on_model_selected=AsyncMock(),
            metadata={"thread_id": "99999"},
        )

        assert result.success is True
        assert "MARKDOWN_V2" in repr(sent["parse_mode"])
        assert "Provider: _Provider One_" in sent["text"]
        assert "Select a model" in sent["text"]
        assert "`model_1`" not in sent["text"]

    @pytest.mark.asyncio
    async def test_back_button_escapes_dynamic_provider_label(self):
        adapter = _make_adapter()
        adapter._model_picker_state["12345"] = {
            "providers": [{"slug": "provider_one", "name": "Provider One", "total_models": 1, "is_current": True}],
            "current_model": "model_1",
            "current_provider": "provider_one",
            "session_key": "s",
            "on_model_selected": AsyncMock(),
            "msg_id": 42,
        }

        query = AsyncMock()
        query.data = "mb"
        query.message = MagicMock()
        query.message.chat_id = 12345
        query.from_user = MagicMock()
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock()

        await adapter._handle_model_picker_callback(query, "mb", "12345")

        edit_kwargs = query.edit_message_text.call_args[1]
        assert "MARKDOWN_V2" in repr(edit_kwargs["parse_mode"])
        assert "Provider: provider\\_one" in edit_kwargs["text"]
        assert "`model_1`" in edit_kwargs["text"]

    @pytest.mark.asyncio
    async def test_single_provider_opens_directly_on_models(self):
        adapter = _make_adapter()
        sent = {}

        async def mock_send_message(**kwargs):
            sent.update(kwargs)
            return SimpleNamespace(message_id=102)

        adapter._send_message_with_thread_fallback = AsyncMock(side_effect=mock_send_message)
        models = ["model-a", "model-b"]
        result = await adapter.send_model_picker(
            chat_id="12345",
            providers=[{
                "slug": "custom:omniroute",
                "name": "omniroute",
                "models": models,
                "total_models": len(models),
                "is_current": True,
            }],
            current_model="model-a",
            current_provider="custom",
            session_key="s",
            on_model_selected=AsyncMock(),
            metadata={},
        )

        assert result.success is True
        assert "Provider: _omniroute_" in sent["text"]
        assert "Select a model" in sent["text"]
        assert "Select a provider" not in sent["text"]
        state = adapter._model_picker_state["12345"]
        assert state["selected_provider"] == "custom:omniroute"
        assert state["model_list"] == models

    @pytest.mark.asyncio
    async def test_duplicate_identical_edit_is_treated_as_noop(self):
        adapter = _make_adapter()
        adapter._model_picker_state["12345"] = {
            "providers": [{"slug": "provider_one", "name": "Provider One", "total_models": 1, "is_current": True}],
            "current_model": "model_1",
            "current_provider": "provider_one",
            "session_key": "s",
            "on_model_selected": AsyncMock(),
            "msg_id": 42,
        }

        query = AsyncMock()
        query.id = "callback-1"
        query.answer = AsyncMock()
        query.edit_message_text = AsyncMock(
            side_effect=Exception(
                "Message is not modified: specified new message content and reply markup are exactly the same"
            )
        )

        await adapter._handle_model_picker_callback(query, "mb", "12345")

        query.answer.assert_awaited_once()


