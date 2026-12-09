"""Control-plane demonstration tests; no production security validation claimed."""
import json

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from control_plane.app import TokenEntry, create_app, from_env

A = "a" * 40
B = "b" * 40
R = "r" * 40


@pytest_asyncio.fixture
async def client(tmp_path):
    db = tmp_path / "test.db"
    app = create_app(f"sqlite+aiosqlite:///{db.as_posix()}", [
        TokenEntry(token=A, tenant="tenant_a", actor="alice", role="operator"),
        TokenEntry(token=B, tenant="tenant_b", actor="bob", role="operator"),
        TokenEntry(token=R, tenant="tenant_a", actor="reader", role="reader"),
    ])
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_authentication_and_roles(client):
    assert (await client.get("/v1/devices")).status_code == 401
    assert (await client.get("/v1/devices", headers=auth("z" * 40))).status_code == 401
    assert (await client.post("/v1/devices", headers=auth(R), json={"serial": "s1", "label": "Meter"})).status_code == 403
    assert (await client.get("/v1/devices", headers=auth(R))).json() == []


@pytest.mark.asyncio
async def test_tenant_isolation_and_quarantine(client):
    created = await client.post("/v1/devices", headers=auth(A), json={"serial": "meter-1", "label": "Meter A"})
    assert created.status_code == 201
    device_id = created.json()["id"]
    assert (await client.get("/v1/devices", headers=auth(B))).json() == []
    assert (await client.post(f"/v1/devices/{device_id}/quarantine", headers=auth(B))).status_code == 404
    assert (await client.post("/v1/devices", headers=auth(B), json={"serial": "meter-1", "label": "Meter B"})).status_code == 201
    assert (await client.post("/v1/devices", headers=auth(A), json={"serial": "meter-1", "label": "Duplicate"})).status_code == 409
    quarantined = await client.post(f"/v1/devices/{device_id}/quarantine", headers=auth(A))
    assert quarantined.json()["status"] == "quarantined"
    await client.post(f"/v1/devices/{device_id}/quarantine", headers=auth(A))
    assert (await client.get("/v1/usage", headers=auth(A))).json() == {"device.quarantined": 1, "device.registered": 1}
    assert (await client.get("/v1/usage", headers=auth(B))).json() == {"device.registered": 1}
    audit = (await client.get("/v1/audit", headers=auth(A))).json()
    assert {event["action"] for event in audit} == {"device.registered", "device.quarantined"}
    assert {event["actor"] for event in audit} == {"alice"}
    assert len((await client.get("/v1/audit", headers=auth(B))).json()) == 1


@pytest.mark.asyncio
async def test_input_rejects_tenant_override(client):
    result = await client.post("/v1/devices", headers=auth(A), json={"serial": "s1", "label": "A", "tenant": "tenant_b"})
    assert result.status_code == 422
    assert (await client.get("/v1/devices", headers=auth(A))).json() == []


def test_configuration_fails_closed(monkeypatch):
    monkeypatch.delenv("GTSP_ADMIN_TOKENS_JSON", raising=False)
    monkeypatch.delenv("GTSP_DATABASE_URL", raising=False)
    with pytest.raises(ValueError):
        from_env()
    monkeypatch.setenv("GTSP_ADMIN_TOKENS_JSON", json.dumps([]))
    with pytest.raises(ValueError):
        from_env()
