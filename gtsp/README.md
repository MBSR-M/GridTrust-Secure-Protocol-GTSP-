# GTSP control-plane demonstration

This is a small, **local demonstration**, not a production SaaS service or a complete GTSP implementation. It uses local SQLite, static bearer tokens in environment configuration, and local HTTP without TLS. It offers an async FastAPI management API, two tenant-scoped roles, quarantine status, and per-tenant audit and usage records. The device protocol and gateway are separate and are not connected to this API. Quarantine is only a database label: it does not revoke credentials, disconnect a device, or enforce access at the gateway or device.

## Setup and run

From the repository root, create a virtual environment and install the demonstration and test dependencies:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".\gtsp[test]"
.\.venv\Scripts\python.exe -m pytest tests\test_control_plane.py -q
```

Create a fresh random token and configure the application in the **same PowerShell session**. This example is for local development; environment variables and shell history are not a production secrets manager.

```powershell
$token = .\.venv\Scripts\python.exe -c "import secrets; print(secrets.token_urlsafe(32))"
$env:GTSP_DATABASE_URL = 'sqlite+aiosqlite:///./gtsp-demo.db'
$env:GTSP_ADMIN_TOKENS_JSON = ConvertTo-Json -Compress -InputObject @(@{token=$token; tenant='utility_a'; actor='operator_1'; role='operator'})
.\.venv\Scripts\python.exe -m uvicorn control_plane.app:from_env --factory --host 127.0.0.1 --port 8000
```

In another PowerShell terminal, securely supply that same temporary token to `$token` and call the local API:

```powershell
$headers = @{Authorization="Bearer $token"}
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/v1/devices -Headers $headers -ContentType 'application/json' -Body '{"serial":"METER-001","label":"Demo meter"}'
Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/devices -Headers $headers
Invoke-RestMethod -Uri http://127.0.0.1:8000/v1/usage -Headers $headers
```

Stop the server with Ctrl+C. No token or database is provided by default. Replacing the configured token requires restarting the server. Do not expose this HTTP server to an untrusted network.

## API

All endpoints require a configured bearer token. Tenant and role come exclusively from the server's token configuration, not request headers or request bodies. Operators can register a device and set quarantine status; readers can inspect their tenant's data. Duplicate serial numbers are rejected within a tenant; a different tenant can use the same serial.

| Method and path | Purpose |
| --- | --- |
| `POST /v1/devices` | Register serial and label |
| `GET /v1/devices?limit=100` | List up to 100 tenant devices |
| `POST /v1/devices/{id}/quarantine` | Set the tenant device's status to quarantined |
| `GET /v1/audit` | First 100 tenant audit records |
| `GET /v1/usage` | Count successful device changes by action |

Audit and usage events for successful mutations are written in the same database transaction as the change. Repeating a sequential quarantine request is a no-op. Usage counts are illustrative and are not billing records.

## Important boundaries

Tokens are static shared bearer secrets held in process configuration; there is no token issuance, rotation API, expiration, SSO, MFA, user management, secure token storage, or protection if a token is stolen. SQLite and application-layer tenant filtering do not provide database row-level isolation. There is no transport TLS, rate limit, request quota, migrations, production database configuration, HA, backup, retention, authoritative billing, device certificate management, gateway enforcement, SIEM export, telemetry, subscription system, or health monitoring. Audit records are mutable database entries, not signed or tamper-evident; denied requests and reads are not recorded. Audit lists are capped without pagination. The server does not enforce exactly-once behavior under concurrent requests.

Deploying this design requires independent security review, secure authentication and authorization, TLS termination, database-level tenant isolation, durable tamper-evident auditing, credential lifecycle and real gateway policy enforcement. Do not use it with real device credentials or critical infrastructure.
