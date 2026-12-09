# GridTrust Secure Protocol (GTSP)

This repository contains **VERGE** (Verified Energy and Resilient Gateway Exchange), a proposed design for secure device-to-device communication for meters, gateways, energy systems and industrial IoT. VERGE is the name of the draft protocol in the specification; GTSP is the repository/project name.

**Status: research design and educational proof of concept, not production-ready.** The design is not a published standard, and no independent cryptographic review, formal verification, penetration testing, safety certification or multi-vendor interoperability testing is claimed.

## Contents

- [VERGE protocol specification](VERGE-protocol-specification.md) — the target design, threat model, advanced-feature proposals, prior-art comparison and roadmap.
- [Python protocol prototype](securelink/README.md) — setup, example and tests.
- [GTSP product and technical plan](docs/GTSP-product-technical-plan.md) — product architecture, security, commercialization, roadmap and pilot proposals.
- [Experimental gateway adapter](gateway/README.md) — simulated meter read over the prototype protocol.
- [Local control-plane demonstration](gtsp/README.md) — tenant-filtered device registry and status API.
- [GTSP Protocol Lab](gtsp_lab/README.md) — an interactive, local-only topology and security simulation.
- [GTSP Lab product requirements](docs/GTSP-Lab-product-requirements.md) — user journeys, proposed architecture and roadmap.

The protocol prototype implements a TLS 1.3 mutually authenticated TCP demonstration, signed scoped capabilities, connection-scoped sequence checking and an in-memory audit chain for a simulated read-only command. Durable replay protection, offline authorization, firmware updates, attestation, signed receipts, group communication, safe transaction recovery and most other advanced features are design work and are not implemented. The disconnected control-plane demo uses local HTTP, static tokens and SQLite; quarantine is a database flag with no device enforcement. See the component READMEs for complete limitations.

## Install and build a wheel

From the repository root in an activated Python 3.10+ virtual environment:

```powershell
python -m pip install -r requirements.txt
python -m pip install .
python -m pip install build
python -m build --wheel
```

The wheel is written to `dist/`. The requirements file lists runtime dependencies; the `build` package is only needed to build the wheel.

## Start GTSP Protocol Lab

From the repository root with the virtual environment active:

```powershell
python -m pip install -e .
python -m gtsp_lab
```

Open `http://127.0.0.1:8765/` and enter the temporary access token printed in that terminal. Keep the terminal open while using the lab; Ctrl+C stops it. A new token is generated at every launch. The lab is a single-user local simulation and does not test real cryptography or devices. Details and limitations are in [GTSP Protocol Lab](gtsp_lab/README.md).

## Run the demonstrations

After installing the root package:

```powershell
python -m verge.demo
python -m gateway.demo
```

Both demos use temporary test keys and a simulated meter value, not real device readings. The protocol tests can be run from `securelink` using `python -m unittest discover -s tests -v`.

## Interactive API documentation

There is no graphical fleet-management dashboard. The control-plane demo provides an interactive FastAPI documentation page. In an activated environment at the repository root, configure a fresh local token and start it:

```powershell
$token = python -c "import secrets; print(secrets.token_urlsafe(32))"
$env:GTSP_DATABASE_URL = 'sqlite+aiosqlite:///./gtsp-demo.db'
$env:GTSP_ADMIN_TOKENS_JSON = ConvertTo-Json -Compress -InputObject @(@{token=$token; tenant='utility_a'; actor='operator_1'; role='operator'})
python -m uvicorn control_plane.app:from_env --factory --host 127.0.0.1 --port 8000
```

Visit `http://127.0.0.1:8000/docs`. Operations require an HTTP `Authorization` header value `Bearer <token>`; the token is stored in `$token` in the terminal where the server started. Stop the server with Ctrl+C. This is for local API testing only. See [control-plane demo](gtsp/README.md) for endpoint details and limitations.

## License

See [LICENSE](LICENSE).
