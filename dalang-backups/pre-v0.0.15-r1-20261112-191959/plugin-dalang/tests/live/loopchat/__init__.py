# Copyright 2026 Ateng
# SPDX-License-Identifier: Apache-2.0
"""LoopChat: platform chat lokal untuk tes live Dalang (BUKAN untuk produksi).

Pesan masuk lewat TCP lokal, satu baris JSON {"chat_id","user_id","text"} -> adapter.handle_message() -> pipeline gateway
Hermes yang sama dengan Telegram (sesi, otorisasi, slash command, hook, injeksi plugin). Balasan agent ditulis
sebagai baris JSON ke berkas LOOPCHAT_OUT.
"""
import asyncio
import json
import os
import time

from gateway.config import Platform
from gateway.platforms.base import BasePlatformAdapter, MessageEvent, MessageType, SendResult


class LoopChatAdapter(BasePlatformAdapter):
    def __init__(self, config, **kw):
        super().__init__(config=config, platform=Platform("loopchat"))
        self.port = int(os.getenv("LOOPCHAT_PORT", "18733"))
        self.out = os.getenv("LOOPCHAT_OUT", "/tmp/loopchat.out")
        self._server = None

    def name(self) -> str:
        return "LoopChat"

    async def connect(self, *, is_reconnect: bool = False) -> bool:
        self._server = await asyncio.start_server(self._client, "127.0.0.1", self.port)
        self._mark_connected()
        return True

    async def disconnect(self) -> None:
        if self._server:
            self._server.close()

    async def _client(self, reader, writer):
        line = await reader.readline()
        try:
            d = json.loads(line.decode())
        except Exception:
            writer.close()
            return
        source = self.build_source(chat_id=str(d["chat_id"]), chat_name=str(d["chat_id"]), chat_type="dm",
                                   user_id=str(d["user_id"]), user_name="po")
        ev = MessageEvent(text=d["text"], message_type=MessageType.TEXT, source=source,
                          message_id=str(int(time.time() * 1000)))
        asyncio.create_task(self.handle_message(ev))
        writer.write(b'{"ok": true}\n')
        await writer.drain()
        writer.close()

    async def send(self, chat_id, content, reply_to=None, metadata=None):
        with open(self.out, "a") as f:
            f.write(json.dumps({"ts": time.time(), "chat_id": chat_id, "content": content}) + "\n")
        return SendResult(success=True, message_id=str(int(time.time() * 1000)))

    async def send_typing(self, chat_id, metadata=None) -> None:
        pass

    async def get_chat_info(self, chat_id):
        return {"name": chat_id, "type": "dm"}


def register(ctx):
    ctx.register_platform(
        name="loopchat", label="LoopChat",
        adapter_factory=lambda cfg: LoopChatAdapter(cfg),
        check_fn=lambda: True,
        validate_config=lambda cfg: True,
        is_connected=lambda cfg: True,
        required_env=[],
        env_enablement_fn=lambda: {"port": int(os.getenv("LOOPCHAT_PORT", "18733"))},
        allowed_users_env="LOOPCHAT_ALLOWED_USERS",
        allow_all_env="LOOPCHAT_ALLOW_ALL_USERS",
        emoji="🔁",
    )
