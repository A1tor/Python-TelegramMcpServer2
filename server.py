"""Telegram MCP server — exposes Telethon operations as MCP tools."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from mcp.server.fastmcp import FastMCP

from telegram_client import get_client

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

mcp = FastMCP("telegram")


def _parse_chat(chat: str | int) -> str | int:
    if isinstance(chat, int):
        return chat
    s = chat.strip()
    return int(s) if s.lstrip("-").isdigit() else s


def _dialog_dict(d: Any) -> dict:
    return {
        "id": d.id,
        "name": d.name,
        "is_user": d.is_user,
        "is_group": d.is_group,
        "is_channel": d.is_channel,
        "unread_count": d.unread_count,
        "date": d.date.isoformat() if d.date else None,
    }


def _message_dict(m: Any) -> dict:
    return {
        "id": m.id,
        "date": m.date.isoformat() if m.date else None,
        "text": m.text,
        "sender_id": m.sender_id,
        "out": m.out,
        "reply_to_msg_id": getattr(m.reply_to, "reply_to_msg_id", None) if m.reply_to else None,
        "has_media": m.media is not None,
        "media_type": type(m.media).__name__ if m.media else None,
    }


def _user_dict(u: Any) -> dict:
    return {
        "id": u.id,
        "username": getattr(u, "username", None),
        "first_name": getattr(u, "first_name", None),
        "last_name": getattr(u, "last_name", None),
        "phone": getattr(u, "phone", None),
        "is_bot": getattr(u, "bot", False),
    }


@mcp.tool()
async def get_me() -> dict:
    """Return the authenticated user's profile."""
    return _user_dict(await (await get_client()).get_me())


@mcp.tool()
async def list_dialogs(limit: int = 20) -> list[dict]:
    """List the most recent dialogs (chats, groups, channels)."""
    client = await get_client()
    return [_dialog_dict(d) for d in await client.get_dialogs(limit=limit)]


@mcp.tool()
async def get_messages(chat: str | int, limit: int = 20) -> list[dict]:
    """Fetch the most recent messages from a chat (id, @username, or phone)."""
    client = await get_client()
    msgs = await client.get_messages(_parse_chat(chat), limit=limit)
    return [_message_dict(m) for m in msgs]


@mcp.tool()
async def search_messages(chat: str | int, query: str, limit: int = 20) -> list[dict]:
    """Search messages in a chat by substring."""
    client = await get_client()
    msgs = await client.get_messages(_parse_chat(chat), limit=limit, search=query)
    return [_message_dict(m) for m in msgs]


@mcp.tool()
async def send_message(chat: str | int, text: str, reply_to: int | None = None) -> dict:
    """Send a text message to a chat; optionally reply to a message id."""
    client = await get_client()
    sent = await client.send_message(_parse_chat(chat), text, reply_to=reply_to)
    return _message_dict(sent)


@mcp.tool()
async def list_contacts() -> list[dict]:
    """List saved Telegram contacts."""
    from telethon.tl.functions.contacts import GetContactsRequest

    client = await get_client()
    result = await client(GetContactsRequest(hash=0))
    return [_user_dict(u) for u in result.users]


@mcp.tool()
async def resolve_username(username: str) -> dict:
    """Resolve a @username to its entity (user, channel, or group)."""
    entity = await (await get_client()).get_entity(username)
    return {
        "id": entity.id,
        "type": type(entity).__name__,
        "username": getattr(entity, "username", None),
        "title": getattr(entity, "title", None),
        "first_name": getattr(entity, "first_name", None),
        "last_name": getattr(entity, "last_name", None),
    }


@mcp.tool()
async def download_media(chat: str | int, message_id: int, dest_dir: str) -> dict:
    """Download media attached to a message into dest_dir. Returns the saved path."""
    client = await get_client()
    dest = Path(dest_dir).expanduser().resolve()
    dest.mkdir(parents=True, exist_ok=True)
    msg = await client.get_messages(_parse_chat(chat), ids=message_id)
    if not msg or not msg.media:
        return {"ok": False, "error": "No media on that message"}
    path = await msg.download_media(file=str(dest))
    return {"ok": True, "path": path}


@mcp.tool()
async def send_file(chat: str | int, file_path: str, caption: str | None = None) -> dict:
    """Send a local file (image, video, document) to a chat."""
    client = await get_client()
    path = Path(file_path).expanduser().resolve()
    if not path.is_file():
        return {"ok": False, "error": f"File not found: {path}"}
    sent = await client.send_file(_parse_chat(chat), str(path), caption=caption)
    return _message_dict(sent)


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
