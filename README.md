# GridTrust Secure Protocol (GTSP)

This repository contains **VERGE** (Verified Energy and Resilient Gateway Exchange), a proposed design for secure device-to-device communication for meters, gateways, energy systems and industrial IoT. VERGE is the name of the draft protocol in the specification; GTSP is the repository/project name.

**Status: research design and educational proof of concept, not production-ready.** The design is not a published standard, and no independent cryptographic review, formal verification, penetration testing, safety certification or multi-vendor interoperability testing is claimed.

## Contents

- [VERGE protocol specification](VERGE-protocol-specification.md) — the target design, threat model, advanced-feature proposals, prior-art comparison and roadmap.
- [Python protocol prototype](securelink/README.md) — setup, example and tests.
- [GTSP product and technical plan](docs/GTSP-product-technical-plan.md) — product architecture, security, commercialization, roadmap and pilot proposals.
- [Experimental gateway adapter](gateway/README.md) — simulated meter read over the prototype protocol.
- [Local control-plane demonstration](gtsp/README.md) — tenant-filtered device registry and status API.

The protocol prototype implements a TLS 1.3 mutually authenticated TCP demonstration, signed scoped capabilities, connection-scoped sequence checking and an in-memory audit chain for a simulated read-only command. Durable replay protection, offline authorization, firmware updates, attestation, signed receipts, group communication, safe transaction recovery and most other advanced features are design work and are not implemented. The disconnected control-plane demo uses local HTTP, static tokens and SQLite; quarantine is a database flag with no device enforcement. See the component READMEs for complete limitations.

## Run the demonstration

From `securelink` in PowerShell with Python 3.10 or later:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install .
.\.venv\Scripts\python.exe -m examples.demo
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Use an installed Python version of at least 3.10 in place of `py -3.13` if needed. Demo certificates and keys are generated locally for testing only.

## License

See [LICENSE](LICENSE).
