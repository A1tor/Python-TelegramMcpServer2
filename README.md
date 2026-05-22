# telegram-mcp-2

Minimal Telegram MCP server for Claude — Telethon + `StringSession` + `keyring`.

## Setup

```powershell
uv sync
```

Add `util/globalValues.py` (manual) defining:

```python
TELEGRAM_MCP = "telegram_mcp"
TELEGRAM_API_ID = "TELEGRAM_API_ID"
TELEGRAM_API_HASH = "TELEGRAM_API_HASH"
TELEGRAM_SESSION_NAME = "TELEGRAM_SESSION_NAME"
TELEGRAM_SESSION_STRING = "TELEGRAM_SESSION_STRING"
```

Then store credentials in keyring once (Python REPL):

```python
import keyring
from util.globalValues import TELEGRAM_MCP, TELEGRAM_API_ID, TELEGRAM_API_HASH, TELEGRAM_SESSION_STRING

keyring.set_password(TELEGRAM_MCP, TELEGRAM_API_ID,        "123456")
keyring.set_password(TELEGRAM_MCP, TELEGRAM_API_HASH,      "abcd...hash")
keyring.set_password(TELEGRAM_MCP, TELEGRAM_SESSION_STRING, "1ApWa...string")
```

Generate the session string with Telethon's `StringSession.save()` after a one-time interactive login.

## Run

```powershell
uv run telegram-mcp-2
```

## Claude Desktop config

```json
{
  "mcpServers": {
    "telegram": {
      "command": "uv",
      "args": ["--directory", "C:\\Users\\aitor\\OneDrive\\Desktop\\claude\\telegram-mcp-2", "run", "telegram-mcp-2"]
    }
  }
}
```

## Tools

`get_me`, `list_dialogs`, `get_messages`, `search_messages`, `send_message`, `list_contacts`, `resolve_username`, `download_media`, `send_file`.
