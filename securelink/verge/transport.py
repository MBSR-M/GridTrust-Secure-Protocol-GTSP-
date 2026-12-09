"""TLS 1.3 TCP reference: intentionally excludes persistent recovery."""
from __future__ import annotations

import asyncio
import hashlib
import ssl
import struct
from typing import Any, Mapping
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from .protocol import AuditChain, MAX_FRAME, ProtocolError, canonical, parse, verify_capability

def server_tls(cert: str, key: str, ca: str) -> ssl.SSLContext:
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(cert, key)
    ctx.load_verify_locations(cafile=ca)
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.num_tickets = 0
    return ctx

def client_tls(cert: str, key: str, ca: str) -> ssl.SSLContext:
    ctx = ssl.create_default_context(ssl.Purpose.SERVER_AUTH, cafile=ca)
    ctx.minimum_version = ctx.maximum_version = ssl.TLSVersion.TLSv1_3
    ctx.load_cert_chain(cert, key)
    ctx.check_hostname = True
    return ctx

async def read_frame(reader: asyncio.StreamReader) -> dict[str, Any]:
    size = struct.unpack("!I", await reader.readexactly(4))[0]
    if size == 0 or size > MAX_FRAME:
        raise ProtocolError("invalid frame size")
    obj = parse(await reader.readexactly(size))
    if not isinstance(obj, dict):
        raise ProtocolError("invalid frame")
    return obj

async def write_frame(writer: asyncio.StreamWriter, obj: dict[str, Any]) -> None:
    data = canonical(obj)
    if not 0 < len(data) <= MAX_FRAME:
        raise ProtocolError("invalid frame size")
    writer.write(struct.pack("!I", len(data)) + data)
    await writer.drain()

def peer_fingerprint(writer: asyncio.StreamWriter) -> str:
    conn = writer.get_extra_info("ssl_object")
    cert = conn.getpeercert(binary_form=True) if conn else None
    if not cert:
        raise ProtocolError("peer certificate required")
    return hashlib.sha256(cert).hexdigest()

class VergeServer:
    def __init__(self, identity: str, peer_pins: Mapping[str, str], issuers: Mapping[str, Ed25519PublicKey]) -> None:
        # peer_pins maps SHA-256 certificate fingerprints to local identity strings.
        self.identity, self.peer_pins, self.issuers = identity, dict(peer_pins), dict(issuers)
        self.revoked: set[str] = set()
        self.audit = AuditChain()
        self._server: asyncio.AbstractServer | None = None

    async def start(self, host: str, port: int, tls: ssl.SSLContext) -> asyncio.AbstractServer:
        self._server = await asyncio.start_server(self._handle, host, port, ssl=tls, ssl_handshake_timeout=10)
        return self._server

    async def _handle(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        try:
            subject = self.peer_pins.get(peer_fingerprint(writer))
            if subject is None:
                raise ProtocolError("untrusted peer")
            expected = 1
            while True:
                msg = await asyncio.wait_for(read_frame(reader), 30)
                if set(msg) != {"version", "sequence", "command_id", "operation", "parameters", "capability"}:
                    raise ProtocolError("invalid request")
                if type(msg["version"]) is not int or msg["version"] != 1 or type(msg["sequence"]) is not int or msg["sequence"] != expected:
                    raise ProtocolError("invalid sequence")
                if not isinstance(msg["command_id"], str) or not 1 <= len(msg["command_id"]) <= 128:
                    raise ProtocolError("invalid command")
                params = msg["parameters"]
                if (msg["operation"] != "meter.read" or not isinstance(params, dict)
                        or set(params) != {"channel"} or type(params["channel"]) is not int or params["channel"] != 1):
                    raise ProtocolError("unsupported operation")
                verify_capability(msg["capability"], self.issuers, subject=subject,
                                  audience=self.identity, operation="meter.read", revoked=self.revoked)
                # Demonstration value, not an actual meter measurement.
                response = {"version": 1, "sequence": expected, "command_id": msg["command_id"],
                            "status": "ok", "result": {"channel": 1, "value": 42, "unit": "Wh"}}
                self.audit.append({"subject": subject, "command_id": msg["command_id"], "operation": "meter.read", "status": "ok"})
                await write_frame(writer, response)
                expected += 1
        except (ProtocolError, asyncio.IncompleteReadError, asyncio.TimeoutError, ConnectionError, ssl.SSLError):
            pass
        finally:
            writer.close()
            try:
                await writer.wait_closed()
            except (ConnectionError, ssl.SSLError):
                pass

    async def close(self) -> None:
        if self._server:
            self._server.close()
            await self._server.wait_closed()

class VergeClient:
    def __init__(self, reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
        self.reader, self.writer = reader, writer
        self.sequence = 1
        self.lock = asyncio.Lock()

    @classmethod
    async def connect(cls, host: str, port: int, tls: ssl.SSLContext, server_name: str, expected_pin: str) -> VergeClient:
        reader, writer = await asyncio.open_connection(host, port, ssl=tls, server_hostname=server_name, ssl_handshake_timeout=10)
        if peer_fingerprint(writer) != expected_pin:
            writer.close()
            await writer.wait_closed()
            raise ProtocolError("untrusted server")
        return cls(reader, writer)

    async def execute(self, command_id: str, operation: str, parameters: dict[str, Any], capability: dict[str, Any], timeout: float = 10) -> dict[str, Any]:
        async with self.lock:
            try:
                await asyncio.wait_for(write_frame(self.writer, {"version": 1, "sequence": self.sequence, "command_id": command_id,
                       "operation": operation, "parameters": parameters, "capability": capability}), timeout)
                response = await asyncio.wait_for(read_frame(self.reader), timeout)
                if set(response) != {"version", "sequence", "command_id", "status", "result"} or response["version"] != 1 or response["sequence"] != self.sequence or response["command_id"] != command_id:
                    raise ProtocolError("invalid response")
                self.sequence += 1
                return response
            except (Exception, asyncio.CancelledError):
                # A timed-out write or response is ambiguous; never reuse this session.
                self.writer.close()
                raise

    async def __aenter__(self) -> VergeClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        self.writer.close()
        try:
            await self.writer.wait_closed()
        except (ConnectionError, ssl.SSLError):
            pass
