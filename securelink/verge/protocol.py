"""Small, strict prototype primitives; no custom cryptography."""
from __future__ import annotations

import base64
import hashlib
import json
import time
from dataclasses import asdict, dataclass
from typing import Any, Mapping

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

MAX_FRAME = 65536
DOMAIN = b"VERGE-CAPABILITY-V1\x00"

class ProtocolError(Exception):
    """A generic invalid or unauthorized input."""

def canonical(value: Any) -> bytes:
    try:
        return json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")
    except (TypeError, ValueError, RecursionError) as e:
        raise ProtocolError("invalid encoding") from e

def parse(data: bytes) -> Any:
    def unique(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        d: dict[str, Any] = {}
        for k, v in pairs:
            if k in d:
                raise ProtocolError("duplicate key")
            d[k] = v
        return d
    try:
        value = json.loads(data.decode("ascii"), object_pairs_hook=unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(ProtocolError("invalid number")))
        if canonical(value) != data:
            raise ProtocolError("noncanonical encoding")
        return value
    except (ValueError, UnicodeError, RecursionError) as e:
        raise ProtocolError("invalid JSON") from e

def unb64(s: str) -> bytes:
    try:
        if not isinstance(s, str) or len(s) > 1024:
            raise ValueError()
        return base64.b64decode(s.encode("ascii"), altchars=b"-_", validate=True)
    except (ValueError, UnicodeError) as e:
        raise ProtocolError("invalid signature encoding") from e

@dataclass(frozen=True)
class Capability:
    issuer: str
    subject: str
    audience: str
    operation: str
    token_id: str
    not_before: int
    expires: int

def issue_capability(cap: Capability, key: Ed25519PrivateKey) -> dict[str, Any]:
    body = asdict(cap)
    sig = base64.urlsafe_b64encode(key.sign(DOMAIN + canonical(body))).decode("ascii")
    return {"body": body, "signature": sig}

def verify_capability(token: Any, issuers: Mapping[str, Ed25519PublicKey], *, subject: str,
                      audience: str, operation: str, revoked: set[str], now: int | None = None) -> Capability:
    if not isinstance(token, dict) or set(token) != {"body", "signature"} or not isinstance(token["body"], dict):
        raise ProtocolError("invalid capability")
    body = token["body"]
    if set(body) != set(Capability.__dataclass_fields__):
        raise ProtocolError("invalid capability")
    strings = ("issuer", "subject", "audience", "operation", "token_id")
    if any(not isinstance(body[x], str) or not 1 <= len(body[x]) <= 128 for x in strings):
        raise ProtocolError("invalid capability")
    if any(type(body[x]) is not int or not 0 <= body[x] <= 2**63-1 for x in ("not_before", "expires")):
        raise ProtocolError("invalid capability")
    cap = Capability(**body)
    key = issuers.get(cap.issuer)
    if key is None:
        raise ProtocolError("invalid capability")
    try:
        key.verify(unb64(token["signature"]), DOMAIN + canonical(body))
    except (InvalidSignature, ValueError) as e:
        raise ProtocolError("invalid capability") from e
    t = int(time.time()) if now is None else now
    if not (cap.not_before <= t < cap.expires) or cap.expires - cap.not_before > 3600:
        raise ProtocolError("expired capability")
    if (cap.subject, cap.audience, cap.operation) != (subject, audience, operation) or cap.token_id in revoked:
        raise ProtocolError("unauthorized")
    return cap

class AuditChain:
    """In-memory hash chain, unanchored and therefore not proof of completeness."""
    def __init__(self) -> None:
        self.head = "0" * 64
        self.records: list[dict[str, Any]] = []
    def append(self, event: dict[str, Any]) -> None:
        record = {"previous": self.head, "event": event}
        self.head = hashlib.sha256(canonical(record)).hexdigest()
        self.records.append({**record, "hash": self.head})
