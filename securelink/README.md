# VERGE educational TCP prototype

This small, runnable proof of concept accompanies the proposed VERGE architecture. It is **not production software**, an interoperable implementation of the proposed specification, or evidence of certification. It handles one fictional, read-only `meter.read` command. It uses Python 3.10+ and the `cryptography` library.

## Run on Windows

From this directory in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m examples.demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Any suitable Python 3.10+ can replace `py -3.13`. The demonstration generates a temporary local test CA and unencrypted test private keys, and destroys the temporary directory when it exits. Its value of `42 Wh` is simulated. Never use these credentials or this generator for deployed devices.

## What actually runs

- A TCP connection protected by TLS 1.3, with both peer certificates checked against a test CA. The client also validates the TLS hostname and pins the server's certificate SHA-256 fingerprint. The server maps the client's exact certificate fingerprint to a configured identity. No early data or resumption tickets are configured by the demo server.
- Four-byte unsigned big-endian frame length followed by at most 65,536 bytes of deterministic ASCII JSON. The decoder rejects duplicate keys, invalid constants, noncanonical encodings, and non-object frames. This is a Python-specific prototype encoding, not the target specification's CBOR wire format or a cross-language canonical JSON standard.
- Per-connection strictly increasing sequence numbers beginning at one. A duplicate or out-of-order sequence terminates the connection. They do not provide durable, cross-session replay or duplicate protection.
- An Ed25519-signed capability: issuer, subject, audience, operation, token ID, not-before and expiry. The server checks its signature, trusted issuer, exact subject/audience/operation, time window, and an in-memory revocation set. The token validity window is capped at one hour and depends on the verifier's correct wall clock. A reusable capability is authorization, not a one-use command or replay guarantee.
- Minimal in-memory hash-chained successful audit records. They are neither signed nor externally anchored and can be truncated or replaced. Timeouts, invalid inputs and authorization failures close the connection rather than exposing detailed errors. Client closes the connection after an ambiguous timeout or cancellation.

## Not implemented

Persistent replay/idempotency state, offline tokens, message receipts, device identity provisioning or renewal, secure time, credential revocation checking, signed audit checkpoints, session resumption and key updates, user approvals, attestation, firmware updates, rollback protection, events, groups, measurement proofs, transport profiles beyond TCP, rate limits, connection quotas, complete error responses, reliable transactions, post-compromise recovery and safe actuation. The operating system, Python, OpenSSL, certificate validation and private-key storage form part of the trust boundary. This reference has not received independent cryptographic review, formal verification, fuzzing, penetration testing, safety assessment, or interoperability testing.

The server's `peer_pins` and issuer public keys must come from a trusted out-of-band source. A real product must independently design rotation, revocation, persistent state, resource limits, monitoring, and safety behavior. TLS encrypts in transit only: it does not protect a compromised endpoint, prevent metadata analysis, or guarantee that a real meter measurement is accurate. The caller must use the supplied secure TLS context constructors and guard the capability issuer's signing key; neither is enforced against hostile local code.
