"""Single-user loopback-only teaching lab; not a production control plane."""
from __future__ import annotations

import asyncio
import hmac
import json
import secrets
import sqlite3
import time
import uuid
from collections import deque
from contextlib import asynccontextmanager, closing
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from .models import Login, RunRequest, SaveLab
from .simulator import run

MAX_BODY = 131072
MAX_LABS = 100
STATIC = Path(__file__).parent / "static"


class Store:
    """A separate local SQLite store containing non-secret scenario data only."""
    def __init__(self, path: Path):
        self.path = path

    def init(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("CREATE TABLE IF NOT EXISTS labs (id TEXT PRIMARY KEY, name TEXT NOT NULL, scenario TEXT NOT NULL, updated_at TEXT NOT NULL)")

    def list(self) -> list[dict]:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            rows = db.execute("SELECT id, name, updated_at FROM labs ORDER BY updated_at DESC, id LIMIT ?", (MAX_LABS,)).fetchall()
            return [dict(row) for row in rows]

    def get(self, lab_id: str) -> dict | None:
        with closing(sqlite3.connect(self.path)) as db, db:
            db.row_factory = sqlite3.Row
            row = db.execute("SELECT id, name, scenario, updated_at FROM labs WHERE id=?", (lab_id,)).fetchone()
            if row is None:
                return None
            value = dict(row)
            value["scenario"] = json.loads(value["scenario"])
            return value

    def save(self, lab_id: str, data: SaveLab, create: bool) -> dict | None:
        scenario = data.scenario.model_dump_json()
        with closing(sqlite3.connect(self.path)) as db, db:
            db.execute("BEGIN IMMEDIATE")
            if create:
                count = db.execute("SELECT COUNT(*) FROM labs").fetchone()[0]
                if count >= MAX_LABS:
                    raise ValueError("Maximum number of saved labs reached")
                db.execute("INSERT INTO labs VALUES (?, ?, ?, strftime('%Y-%m-%dT%H:%M:%fZ','now'))", (lab_id, data.name, scenario))
            else:
                cursor = db.execute("UPDATE labs SET name=?, scenario=?, updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?", (data.name, scenario, lab_id))
                if cursor.rowcount == 0:
                    return None
        return self.get(lab_id)


def create_app(token: str, db_path: Path, *, testing: bool = False) -> FastAPI:
    if len(token) < 32:
        raise ValueError("A randomly generated token of at least 32 characters is required")
    store = Store(Path(db_path))
    sessions: set[str] = set()
    attempts: deque[float] = deque()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        await asyncio.to_thread(store.init)
        yield
        sessions.clear()

    app = FastAPI(title="GTSP Lab simulator", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.mount("/static", StaticFiles(directory=STATIC, check_dir=False), name="static")

    @app.middleware("http")
    async def safety(request: Request, call_next):
        host = request.url.hostname
        allowed_hosts = {"127.0.0.1", "localhost", "::1"}
        if testing:
            allowed_hosts.add("testserver")
        if host not in allowed_hosts:
            return JSONResponse({"detail": "Loopback access only"}, status_code=403)
        client = request.client.host if request.client else ""
        if client not in {"127.0.0.1", "::1"} and not (testing and client == "testclient"):
            return JSONResponse({"detail": "Loopback access only"}, status_code=403)
        origin = request.headers.get("origin")
        if origin:
            parsed = urlsplit(origin)
            if parsed.scheme != request.url.scheme or parsed.netloc.lower() != request.url.netloc.lower() or parsed.path not in ("", "/"):
                return JSONResponse({"detail": "Cross-origin request denied"}, status_code=403)
        if request.method in {"POST", "PUT", "PATCH"}:
            length = request.headers.get("content-length", "")
            if not length.isdigit():
                return JSONResponse({"detail": "Content length required"}, status_code=411)
            if int(length) > MAX_BODY:
                return JSONResponse({"detail": "Request too large"}, status_code=413)
        response = await call_next(request)
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Content-Security-Policy"] = "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; connect-src 'self'; img-src 'self' data:; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
        return response

    def authorized(request: Request) -> bool:
        return request.cookies.get("gtsp_lab_session", "") in sessions

    def require_auth(request: Request) -> None:
        if not authorized(request):
            raise HTTPException(status_code=401, detail="Sign in with the local lab token")

    @app.get("/")
    async def index():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/session")
    async def session(request: Request):
        return {"authenticated": authorized(request)}

    @app.post("/api/login")
    async def login(body: Login, response: Response):
        now = time.monotonic()
        while attempts and attempts[0] < now - 60:
            attempts.popleft()
        if len(attempts) >= 10:
            raise HTTPException(status_code=429, detail="Too many login attempts; try again later")
        if not hmac.compare_digest(body.token, token):
            attempts.append(now)
            raise HTTPException(status_code=401, detail="Invalid token")
        attempts.clear()
        if len(sessions) >= 64:
            raise HTTPException(status_code=429, detail="Too many active sessions")
        session_id = secrets.token_urlsafe(32)
        sessions.add(session_id)
        response.set_cookie("gtsp_lab_session", session_id, httponly=True, samesite="strict", path="/")
        return {"authenticated": True}

    @app.post("/api/logout")
    async def logout(request: Request, response: Response):
        sessions.discard(request.cookies.get("gtsp_lab_session", ""))
        response.delete_cookie("gtsp_lab_session", path="/")
        return {"authenticated": False}

    @app.get("/api/labs")
    async def labs(request: Request):
        require_auth(request)
        return {"labs": await asyncio.to_thread(store.list)}

    @app.get("/api/labs/{lab_id}")
    async def lab_get(lab_id: uuid.UUID, request: Request):
        require_auth(request)
        lab = await asyncio.to_thread(store.get, str(lab_id))
        if lab is None:
            raise HTTPException(status_code=404, detail="Lab not found")
        return lab

    @app.post("/api/labs", status_code=201)
    async def lab_create(body: SaveLab, request: Request):
        require_auth(request)
        try:
            return await asyncio.to_thread(store.save, str(uuid.uuid4()), body, True)
        except ValueError as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

    @app.put("/api/labs/{lab_id}")
    async def lab_update(lab_id: uuid.UUID, body: SaveLab, request: Request):
        require_auth(request)
        lab = await asyncio.to_thread(store.save, str(lab_id), body, False)
        if lab is None:
            raise HTTPException(status_code=404, detail="Lab not found")
        return lab

    @app.post("/api/run")
    async def run_simulation(body: RunRequest, request: Request):
        require_auth(request)
        return run(body)

    return app
