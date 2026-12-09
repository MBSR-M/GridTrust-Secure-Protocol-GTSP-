import unittest
from gateway.meter import GatewayError, MeterGateway

class Peer:
    def __init__(self, result=None):
        self.result = result or {"channel": 1, "value": 42, "unit": "Wh"}
        self.calls = []
    async def execute(self, command_id, operation, parameters, capability, timeout=10):
        self.calls.append((operation, parameters, capability, timeout))
        return {"command_id": command_id, "status": "ok", "result": self.result}

class MeterGatewayTests(unittest.IsolatedAsyncioTestCase):
    async def test_read(self):
        p = Peer()
        r = await MeterGateway(p).read_energy({"demo": "token"})
        self.assertEqual((r.channel, r.value_wh), (1, 42))
        self.assertEqual(p.calls[0][0:2], ("meter.read", {"channel": 1}))
    async def test_wrong_unit(self):
        with self.assertRaises(GatewayError):
            await MeterGateway(Peer({"channel": 1, "value": 42, "unit": "kWh"})).read_energy({})
    async def test_boolean_channel(self):
        with self.assertRaises(ValueError):
            await MeterGateway(Peer()).read_energy({}, channel=True)

class TransportIntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def test_real_tls_read(self):
        import sys, time, tempfile
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "securelink"))
        from examples.certs import setup
        from verge import Capability, VergeClient, VergeServer, client_tls, issue_capability, server_tls
        from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
        with tempfile.TemporaryDirectory() as folder:
            paths = setup(folder)
            issuer = Ed25519PrivateKey.generate()
            now = int(time.time())
            token = issue_capability(Capability("issuer", "gateway", "meter", "meter.read", "id", now-1, now+60), issuer)
            server = VergeServer("meter", {paths["client_pin"]: "gateway"}, {"issuer": issuer.public_key()})
            listener = await server.start("127.0.0.1", 0, server_tls(paths["server_cert"], paths["server_key"], paths["ca"]))
            try:
                port = listener.sockets[0].getsockname()[1]
                client = await VergeClient.connect("127.0.0.1", port, client_tls(paths["client_cert"], paths["client_key"], paths["ca"]), "localhost", paths["server_pin"])
                async with client:
                    reading = await MeterGateway(client).read_energy(token)
                    self.assertEqual(reading.value_wh, 42)
            finally:
                await server.close()
