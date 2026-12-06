"""Launcher for FM27 Tactical Scout local web app."""

from __future__ import annotations

import threading
import time
import webbrowser

import uvicorn


def _open_browser() -> None:
    time.sleep(1.2)
    webbrowser.open("http://127.0.0.1:8727")


if __name__ == "__main__":
    threading.Thread(target=_open_browser, daemon=True).start()
    uvicorn.run("backend.app:app", host="127.0.0.1", port=8727, reload=False)
