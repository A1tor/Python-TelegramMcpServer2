"""Shared Telethon client backed by credentials stored in keyring."""

from __future__ import annotations

import asyncio

import keyring
from telethon import TelegramClient
from telethon.sessions import StringSession

from util.globalValues import (
    TELEGRAM_API_HASH,
    TELEGRAM_API_ID,
    TELEGRAM_MCP,
    TELEGRAM_SESSION_STRING,
)

_client: TelegramClient | None = None
_lock = asyncio.Lock()


def _require(key: str) -> str:
    value = keyring.get_password(TELEGRAM_MCP, key)
    if not value:
        raise RuntimeError(
            f"Missing keyring secret '{key}' under service '{TELEGRAM_MCP}'. "
            f"Set it with keyring.set_password('{TELEGRAM_MCP}', '{key}', ...)."
        )
    return value


async def get_client() -> TelegramClient:
    """Return a connected, authorized Telethon client (created on first call)."""
    global _client
    async with _lock:
        if _client and _client.is_connected():
            return _client
        api_id = int(_require(TELEGRAM_API_ID))
        api_hash = _require(TELEGRAM_API_HASH)
        session_string = _require(TELEGRAM_SESSION_STRING)
        _client = TelegramClient(StringSession(session_string), api_id, api_hash)
        await _client.connect()
        if not await _client.is_user_authorized():
            await _client.disconnect()
            _client = None
            raise RuntimeError(
                "Telegram session not authorized — regenerate TELEGRAM_SESSION_STRING."
            )
        return _client


async def close_client() -> None:
    global _client
    async with _lock:
        if _client and _client.is_connected():
            await _client.disconnect()
        _client = None
