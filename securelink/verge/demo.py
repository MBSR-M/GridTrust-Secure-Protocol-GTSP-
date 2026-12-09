"""Run the simulated protocol demo with `python -m verge.demo`."""
import asyncio
import tempfile
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from verge import Capability, VergeClient, VergeServer, client_tls, issue_capability, server_tls
from verge.demo_certs import setup

async def main() -> None:
    with tempfile.TemporaryDirectory() as folder:
        paths = setup(folder)
        issuer = Ed25519PrivateKey.generate()
        now = int(time.time())
        token = issue_capability(Capability("issuer-1", "gateway-1", "meter-1", "meter.read", "token-1", now-5, now+300), issuer)
        server = VergeServer("meter-1", {paths["client_pin"]: "gateway-1"}, {"issuer-1": issuer.public_key()})
        listener = await server.start("127.0.0.1", 0, server_tls(paths["server_cert"], paths["server_key"], paths["ca"]))
        port = listener.sockets[0].getsockname()[1]
        try:
            client = await VergeClient.connect("127.0.0.1", port, client_tls(paths["client_cert"], paths["client_key"], paths["ca"]), "localhost", paths["server_pin"])
            async with client:
                print(await client.execute("request-1", "meter.read", {"channel": 1}, token))
            print("Audit records:", len(server.audit.records))
        finally:
            await server.close()

if __name__ == "__main__":
    asyncio.run(main())
