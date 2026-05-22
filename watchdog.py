"""
Telegram MCP daemon watchdog.

Run periodically (Windows Task Scheduler / cron). Probes the configured
SSE port. If the daemon is not listening, relaunches it via the local
platform launcher and appends a line to logs/watchdog.log.

Logs only when something happens (start command issued, error). When
the daemon is healthy this script exits silently — safe to run every
minute without spamming the log.

Usage:
    python watchdog.py
    python watchdog.py --port 8765 --host 127.0.0.1
"""
from __future__ import annotations

import argparse
import os
import socket
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "watchdog.log"


def _ensure_log_dir() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)


def _log(msg: str) -> None:
    _ensure_log_dir()
    stamp = datetime.now().isoformat(timespec="seconds")
    line = f"{stamp}  {msg}\n"
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(line)
    except OSError:
        pass
    print(line, end="", flush=True)


def _is_alive(host: str, port: int, timeout: float = 2.0) -> bool:
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect((host, port))
        return True
    except (socket.timeout, ConnectionRefusedError, OSError):
        return False
    finally:
        sock.close()


def _venv_python() -> Path:
    win = ROOT / ".venv" / "Scripts" / "python.exe"
    posix = ROOT / ".venv" / "bin" / "python"
    return win if win.exists() else posix


def _start_daemon(host: str, port: int) -> None:
    py = _venv_python()
    if not py.exists():
        _log(f"ERROR: venv python not found at {py}. Run install.bat / install.sh first.")
        return

    main_py = ROOT / "main.py"
    args = [str(py), str(main_py), "--transport", "sse", "--host", host, "--port", str(port)]

    if os.name == "nt":
        # Detached, no console window. stdout/stderr captured by start_daemon.bat
        # if launched through it; here we send them to logs/daemon.log directly.
        _ensure_log_dir()
        log_path = LOG_DIR / "daemon.log"
        DETACHED_PROCESS = 0x00000008
        CREATE_NO_WINDOW = 0x08000000
        with open(log_path, "a", encoding="utf-8", buffering=1) as logf:
            subprocess.Popen(
                args,
                cwd=str(ROOT),
                stdout=logf,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                creationflags=DETACHED_PROCESS | CREATE_NO_WINDOW,
                close_fds=True,
            )
    else:
        log_path = LOG_DIR / "daemon.log"
        with open(log_path, "a", encoding="utf-8", buffering=1) as logf:
            subprocess.Popen(
                args,
                cwd=str(ROOT),
                stdout=logf,
                stderr=subprocess.STDOUT,
                stdin=subprocess.DEVNULL,
                start_new_session=True,
            )


def main() -> int:
    parser = argparse.ArgumentParser(description="Telegram MCP daemon watchdog")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Also log on healthy probes (noisy; for debugging only).",
    )
    args = parser.parse_args()

    if _is_alive(args.host, args.port):
        if args.verbose:
            _log(f"OK: daemon listening on {args.host}:{args.port}")
        return 0

    _log(f"DOWN: nothing on {args.host}:{args.port} — relaunching daemon")
    try:
        _start_daemon(args.host, args.port)
        _log("Launch command issued.")
        return 0
    except Exception as e:
        _log(f"ERROR: failed to launch daemon: {type(e).__name__}: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
