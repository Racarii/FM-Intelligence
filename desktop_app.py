"""Native Windows desktop entry point for FM27 Intelligence.

Runs the local FastAPI backend on an ephemeral localhost port in a daemon thread
and opens a native Windows Edge WebView2 window via pywebview (no bundled Chromium,
no console window, clean shutdown on window close).
"""

from __future__ import annotations

import logging
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

import uvicorn

from backend.app import USER_DATA_DIR, app as fastapi_app
from backend.version import APP_NAME, APP_VERSION


def _find_free_port(preferred: int = 8727) -> int:
    for port in (preferred, 0):
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(("127.0.0.1", port))
                return int(s.getsockname()[1])
        except OSError:
            continue
    raise RuntimeError("Could not bind a free localhost TCP port")


def _wait_for_server(url: str, timeout_s: float = 12.0) -> bool:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=1.0) as resp:
                if resp.status == 200:
                    return True
        except Exception:
            time.sleep(0.08)
    return False


def _icon_path() -> str | None:
    base = (
        Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
        if getattr(sys, "frozen", False)
        else Path(__file__).resolve().parent
    )
    ico = base / "assets" / "icon.ico"
    return str(ico) if ico.exists() else None


def main() -> None:
    # Silence noisy uvicorn stderr when running as a windowed GUI .exe (sys.stdout/stderr may be None)
    if sys.stdout is None:
        sys.stdout = open(os.devnull, "w", encoding="utf-8")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w", encoding="utf-8")

    logging.basicConfig(level=logging.WARNING)
    port = _find_free_port(8727)
    base_url = f"http://127.0.0.1:{port}"

    config = uvicorn.Config(
        fastapi_app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        access_log=False,
    )
    server = uvicorn.Server(config)
    server.install_signal_handlers = lambda: None

    server_thread = threading.Thread(target=server.run, name="fm27-api", daemon=True)
    server_thread.start()

    if not _wait_for_server(f"{base_url}/api/meta", timeout_s=15.0):
        sys.exit(1)

    webview_storage = USER_DATA_DIR / "webview2"
    webview_storage.mkdir(parents=True, exist_ok=True)

    try:
        import webview

        icon = _icon_path()
        window_kwargs = {
            "title": f"{APP_NAME} v{APP_VERSION}",
            "url": base_url,
            "width": 1440,
            "height": 900,
            "min_size": (1024, 680),
            "background_color": "#1d2033",
            "text_select": True,
        }
        window = webview.create_window(**window_kwargs)

        start_kwargs = {
            "gui": "edgechromium",
            "private_mode": False,
            "storage_path": str(webview_storage),
            "debug": False,
        }
        if icon:
            start_kwargs["icon"] = icon

        webview.start(**start_kwargs)
    except Exception:
        # Graceful fallback if WebView2 runtime is missing on an old Windows install
        webbrowser.open(base_url)
        try:
            while server_thread.is_alive():
                time.sleep(0.5)
        except KeyboardInterrupt:
            pass
    finally:
        server.should_exit = True
        server_thread.join(timeout=2.0)


if __name__ == "__main__":
    main()
