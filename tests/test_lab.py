"""Safety and functionality checks for the local simulation-only lab."""
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from gtsp_lab.app import MAX_BODY, create_app


TOKEN = "test_token_" + "a" * 32
SCENARIO = {
    "nodes": [
        {"id": "m", "name": "Meter", "type": "meter", "x": 10, "y": 20, "capabilities": []},
        {"id": "g", "name": "Gateway", "type": "gateway", "x": 30, "y": 20, "capabilities": ["meter.read"]},
        {"id": "ca", "name": "Authority", "type": "authority", "x": 20, "y": 40, "capabilities": []},
    ],
    "links": [{"id": "link1", "source": "g", "target": "m", "transport": "tcp"}],
}


class LabTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.client = TestClient(create_app(TOKEN, Path(self.directory.name) / "labs.db", testing=True))
        self.client.__enter__()

    def tearDown(self):
        self.client.__exit__(None, None, None)
        self.directory.cleanup()

    def login(self):
        result = self.client.post("/api/login", json={"token": TOKEN})
        self.assertEqual(result.status_code, 200)
        self.assertIn("HttpOnly", result.headers["set-cookie"])
        self.assertIn("SameSite=strict", result.headers["set-cookie"])

    def test_static_app_available(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("GridTrust Protocol Lab", response.text)
        self.assertEqual(self.client.get("/static/app.js").status_code, 200)
        self.assertIn("default-src 'self'", response.headers["content-security-policy"])

    def test_login_required_and_logout(self):
        self.assertEqual(self.client.get("/api/labs").status_code, 401)
        self.assertEqual(self.client.post("/api/login", json={"token": "b" * 32}).status_code, 401)
        self.login()
        self.assertTrue(self.client.get("/api/session").json()["authenticated"])
        self.client.post("/api/logout", json={})
        self.assertEqual(self.client.get("/api/labs").status_code, 401)

    def test_origin_and_host_checks(self):
        self.login()
        self.assertEqual(self.client.post("/api/run", json={"scenario": SCENARIO}, headers={"Origin": "https://attacker.invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/api/labs", headers={"Host": "attacker.invalid"}).status_code, 403)
        self.assertEqual(self.client.get("/api/labs", headers={"Origin": "http://testserver"}).status_code, 200)

    def test_bounded_request_and_schema(self):
        self.login()
        self.assertEqual(self.client.post("/api/run", content=b"x" * (MAX_BODY + 1)).status_code, 413)
        invalid = {"nodes": SCENARIO["nodes"], "links": [{"id": "x", "source": "g", "target": "missing", "transport": "tcp"}]}
        self.assertEqual(self.client.post("/api/run", json={"scenario": invalid}).status_code, 422)
        self.assertEqual(self.client.post("/api/run", json={"scenario": SCENARIO, "attack": "external-network"}).status_code, 422)

    def test_save_load_update(self):
        self.login()
        created = self.client.post("/api/labs", json={"name": "Demo", "scenario": SCENARIO})
        self.assertEqual(created.status_code, 201)
        lab = created.json()
        self.assertEqual(self.client.get(f"/api/labs/{lab['id']}").json()["scenario"], SCENARIO)
        updated = self.client.put(f"/api/labs/{lab['id']}", json={"name": "Changed", "scenario": SCENARIO})
        self.assertEqual(updated.json()["name"], "Changed")
        self.assertEqual(len(self.client.get("/api/labs").json()["labs"]), 1)

    def test_simulation_and_replay(self):
        self.login()
        for attack in ("none", "replay", "expired-capability", "revoked-device"):
            response = self.client.post("/api/run", json={"scenario": SCENARIO, "attack": attack})
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertTrue(body["simulated"])
            self.assertEqual(body["status"], "passed")
            self.assertFalse(body["message"]["encrypted"])
            if attack in ("expired-capability", "revoked-device"):
                self.assertIsNone(body["message"]["value"])
        replay = self.client.post("/api/run", json={"scenario": SCENARIO, "attack": "replay"}).json()
        self.assertTrue(any(e["step"] == "Replay" and e["status"] == "blocked" for e in replay["events"]))

    def test_missing_capability_fails(self):
        self.login()
        scenario = {"nodes": [{**node, "capabilities": []} for node in SCENARIO["nodes"]], "links": SCENARIO["links"]}
        body = self.client.post("/api/run", json={"scenario": scenario}).json()
        self.assertEqual(body["status"], "failed")
        self.assertIsNone(body["message"])


if __name__ == "__main__":
    unittest.main()
