"""Local proof of concept; authentication, isolation, and audit are not production ready."""
import hashlib
import hmac
import json
import os
import re
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import DateTime, String, UniqueConstraint, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class Device(Base):
    __tablename__ = "devices"
    __table_args__ = (UniqueConstraint("tenant_id", "serial", name="uq_device_tenant_serial"),)
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    serial: Mapped[str] = mapped_column(String(128))
    label: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(16), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class AuditRecord(Base):
    __tablename__ = "audit_records"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    actor: Mapped[str] = mapped_column(String(64))
    action: Mapped[str] = mapped_column(String(64))
    target: Mapped[str] = mapped_column(String(36))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class UsageEvent(Base):
    __tablename__ = "usage_events"
    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    tenant_id: Mapped[str] = mapped_column(String(64), index=True)
    metric: Mapped[str] = mapped_column(String(64))
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Identity(BaseModel):
    model_config = ConfigDict(extra="forbid")
    tenant: str = Field(pattern=r"^[a-zA-Z0-9_-]{1,64}$")
    actor: str = Field(pattern=r"^[a-zA-Z0-9_.@-]{1,64}$")
    role: Literal["reader", "operator"]


class TokenEntry(Identity):
    token: str = Field(min_length=32, max_length=512, pattern=r"^[A-Za-z0-9_~-]+$")


class DeviceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    serial: str = Field(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")
    label: str = Field(min_length=1, max_length=128)


class DeviceView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    serial: str
    label: str
    status: str
    created_at: datetime


class AuditView(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    actor: str
    action: str
    target: str
    timestamp: datetime


def create_app(database_url: str, token_entries: list[TokenEntry]) -> FastAPI:
    if not database_url or not token_entries:
        raise ValueError("A database URL and at least one explicit token are required")
    # Prototype supports only the async SQLite driver; no implicit database or secret.
    if not database_url.startswith("sqlite+aiosqlite:///"):
        raise ValueError("Demo supports sqlite+aiosqlite URLs only")
    token_digests: list[tuple[bytes, Identity]] = []
    for entry in token_entries:
        digest = hashlib.sha256(entry.token.encode("ascii")).digest()
        if any(hmac.compare_digest(digest, old) for old, _ in token_digests):
            raise ValueError("Duplicate authentication token")
        token_digests.append((digest, Identity(tenant=entry.tenant, actor=entry.actor, role=entry.role)))
    engine = create_async_engine(database_url)
    sessions = async_sessionmaker(engine, expire_on_commit=False)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        async with engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)
        try:
            yield
        finally:
            await engine.dispose()

    app = FastAPI(title="GTSP control-plane demo", version="0.1", lifespan=lifespan)

    async def authenticate(authorization: Annotated[str | None, Header()] = None) -> Identity:
        error = HTTPException(status_code=401, detail="Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
        if not authorization or len(authorization) > 1024:
            raise error
        scheme, separator, raw = authorization.partition(" ")
        if not separator or scheme.lower() != "bearer" or not re.fullmatch(r"[A-Za-z0-9_~-]{32,512}", raw):
            raise error
        digest = hashlib.sha256(raw.encode("ascii")).digest()
        matched = None
        for candidate, identity in token_digests:
            if hmac.compare_digest(digest, candidate):
                matched = identity
        if matched is None:
            raise error
        return matched

    async def operator(identity: Annotated[Identity, Depends(authenticate)]) -> Identity:
        if identity.role != "operator":
            raise HTTPException(status_code=403, detail="Insufficient role")
        return identity

    async def get_session():
        async with sessions() as session:
            yield session

    def record(session: AsyncSession, identity: Identity, action: str, target: str) -> None:
        now = datetime.now(timezone.utc)
        session.add(AuditRecord(id=str(uuid.uuid4()), tenant_id=identity.tenant, actor=identity.actor,
                                action=action, target=target, timestamp=now))
        session.add(UsageEvent(id=str(uuid.uuid4()), tenant_id=identity.tenant, metric=action, timestamp=now))

    @app.post("/v1/devices", response_model=DeviceView, status_code=status.HTTP_201_CREATED)
    async def register(body: DeviceCreate, identity: Annotated[Identity, Depends(operator)],
                       session: Annotated[AsyncSession, Depends(get_session)]):
        device = Device(id=str(uuid.uuid4()), tenant_id=identity.tenant, serial=body.serial,
                        label=body.label, status="active", created_at=datetime.now(timezone.utc))
        try:
            async with session.begin():
                session.add(device)
                record(session, identity, "device.registered", device.id)
                await session.flush()
        except IntegrityError as exc:
            raise HTTPException(status_code=409, detail="Device serial already registered") from exc
        return device

    @app.get("/v1/devices", response_model=list[DeviceView])
    async def list_devices(identity: Annotated[Identity, Depends(authenticate)],
                           session: Annotated[AsyncSession, Depends(get_session)], limit: int = 100):
        if not 1 <= limit <= 100:
            raise HTTPException(status_code=422, detail="limit must be between 1 and 100")
        rows = await session.scalars(select(Device).where(Device.tenant_id == identity.tenant).order_by(Device.id).limit(limit))
        return rows.all()

    @app.post("/v1/devices/{device_id}/quarantine", response_model=DeviceView)
    async def quarantine(device_id: uuid.UUID, identity: Annotated[Identity, Depends(operator)],
                         session: Annotated[AsyncSession, Depends(get_session)]):
        async with session.begin():
            device = await session.scalar(select(Device).where(Device.id == str(device_id), Device.tenant_id == identity.tenant))
            if device is None:
                raise HTTPException(status_code=404, detail="Device not found")
            if device.status != "quarantined":
                device.status = "quarantined"
                record(session, identity, "device.quarantined", device.id)
        return device

    @app.get("/v1/audit", response_model=list[AuditView])
    async def audit(identity: Annotated[Identity, Depends(authenticate)], session: Annotated[AsyncSession, Depends(get_session)]):
        rows = await session.scalars(select(AuditRecord).where(AuditRecord.tenant_id == identity.tenant).order_by(AuditRecord.timestamp, AuditRecord.id).limit(100))
        return rows.all()

    @app.get("/v1/usage", response_model=dict[str, int])
    async def usage(identity: Annotated[Identity, Depends(authenticate)], session: Annotated[AsyncSession, Depends(get_session)]):
        rows = await session.execute(select(UsageEvent.metric, func.count()).where(UsageEvent.tenant_id == identity.tenant).group_by(UsageEvent.metric))
        return dict(rows.all())

    return app


def from_env() -> FastAPI:
    database_url = os.environ.get("GTSP_DATABASE_URL", "")
    raw_tokens = os.environ.get("GTSP_ADMIN_TOKENS_JSON", "")
    if not raw_tokens:
        raise ValueError("GTSP_ADMIN_TOKENS_JSON must be explicitly configured")
    try:
        parsed = json.loads(raw_tokens)
        if not isinstance(parsed, list):
            raise ValueError("Expected a list")
        entries = [TokenEntry.model_validate(entry) for entry in parsed]
    except (ValueError, TypeError) as exc:
        raise ValueError("Invalid GTSP_ADMIN_TOKENS_JSON") from exc
    return create_app(database_url, entries)
