import asyncio
import tempfile
import time
import unittest
from dataclasses import replace
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from examples.certs import setup
from verge import Capability, VergeClient, VergeServer, client_tls, issue_capability, server_tls
from verge.protocol import ProtocolError, canonical, parse, verify_capability
from verge.transport import read_frame, write_frame

class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.key = Ed25519PrivateKey.generate()
        self.cap = Capability("issuer", "client", "meter", "meter.read", "id", 10, 50)
        self.token = issue_capability(self.cap, self.key)
    def verify(self, token=None, **kwargs):
        return verify_capability(token or self.token, {"issuer": self.key.public_key()}, subject=kwargs.get("subject", "client"), audience="meter", operation="meter.read", revoked=kwargs.get("revoked", set()), now=kwargs.get("now", 20))
    def test_valid(self):
        self.assertEqual(self.verify(), self.cap)
    def test_expired(self):
        with self.assertRaises(ProtocolError): self.verify(now=50)
    def test_wrong_device(self):
        with self.assertRaises(ProtocolError): self.verify(subject="attacker")
    def test_revoked(self):
        with self.assertRaises(ProtocolError): self.verify(revoked={"id"})
    def test_tampering(self):
        self.token["body"]["audience"] = "other"
        with self.assertRaises(ProtocolError): self.verify()
    def test_parsing(self):
        for raw in (b'{"a":1,"a":1}', b'{"a": 1}', b'{"x":NaN}'):
            with self.assertRaises(ProtocolError): parse(raw)
        self.assertEqual(parse(canonical({"a": [1, True]})), {"a": [1, True]})

class IntegrationTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.p = setup(self.folder.name)
        self.issuer = Ed25519PrivateKey.generate()
        self.server = VergeServer("meter", {self.p["client_pin"]: "client"}, {"issuer": self.issuer.public_key()})
        self.listener = await self.server.start("127.0.0.1", 0, server_tls(self.p["server_cert"], self.p["server_key"], self.p["ca"]))
        self.port = self.listener.sockets[0].getsockname()[1]
        self.clientctx = client_tls(self.p["client_cert"], self.p["client_key"], self.p["ca"])
        now = int(time.time())
        self.token = issue_capability(Capability("issuer", "client", "meter", "meter.read", "token", now-1, now+60), self.issuer)
    async def asyncTearDown(self):
        await self.server.close()
        self.folder.cleanup()
    async def client(self):
        return await VergeClient.connect("127.0.0.1", self.port, self.clientctx, "localhost", self.p["server_pin"])
    async def test_round_trip(self):
        async with await self.client() as client:
            for n in range(2):
                result = await client.execute(str(n), "meter.read", {"channel": 1}, self.token)
                self.assertEqual(result["result"]["value"], 42)
        self.assertEqual(len(self.server.audit.records), 2)
    async def test_duplicate_sequence_disconnect(self):
        async with await self.client() as client:
            request = {"version": 1, "sequence": 1, "command_id": "x", "operation": "meter.read", "parameters": {"channel": 1}, "capability": self.token}
            await write_frame(client.writer, request)
            await read_frame(client.reader)
            await write_frame(client.writer, request)
            with self.assertRaises(asyncio.IncompleteReadError):
                await read_frame(client.reader)
    async def test_bad_server_pin(self):
        with self.assertRaises(ProtocolError):
            await VergeClient.connect("127.0.0.1", self.port, self.clientctx, "localhost", "0" * 64)
    async def test_wrong_capability_subject_rejected(self):
        now = int(time.time())
        bad = issue_capability(Capability("issuer", "other-client", "meter", "meter.read", "token", now-1, now+60), self.issuer)
        async with await self.client() as client:
            with self.assertRaises(asyncio.IncompleteReadError):
                await client.execute("x", "meter.read", {"channel": 1}, bad)
        self.assertEqual(len(self.server.audit.records), 0)
    async def test_boolean_channel_rejected(self):
        async with await self.client() as client:
            with self.assertRaises(asyncio.IncompleteReadError):
                await client.execute("x", "meter.read", {"channel": True}, self.token)

if __name__ == "__main__": unittest.main()
