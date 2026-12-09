"""Launch a single-user lab with an ephemeral token on loopback only."""
from __future__ import annotations

import secrets
from pathlib import Path

import uvicorn

from .app import create_app


def main() -> None:
    token = secrets.token_urlsafe(32)
    path = Path.cwd() / ".gtsp-lab" / "labs.sqlite3"
    print("GTSP Lab: local simulation only; not real cryptographic or device tests.", flush=True)
    print("Open: http://127.0.0.1:8765/", flush=True)
    print(f"Local login token (valid until server stops): {token}", flush=True)
    print(f"Scenario store: {path}", flush=True)
    print("The token changes and all login sessions expire when this process stops.", flush=True)
    uvicorn.run(create_app(token, path), host="127.0.0.1", port=8765, log_level="warning")


if __name__ == "__main__":
    main()
