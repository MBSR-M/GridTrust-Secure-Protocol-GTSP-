"""Local demonstration only; creates temporary credentials and mock readings."""
import asyncio
import tempfile
import time
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from verge.demo_certs import setup
from verge import Capability, VergeClient, VergeServer, client_tls, issue_capability, server_tls
from gateway.meter import MeterGateway

async def main():
    with tempfile.TemporaryDirectory() as directory:
        paths = setup(directory)
        issuer = Ed25519PrivateKey.generate()
        now = int(time.time())
        capability = issue_capability(Capability("demo-issuer", "demo-gateway", "demo-meter", "meter.read", "demo-token", now-1, now+60), issuer)
        server = VergeServer("demo-meter", {paths["client_pin"]: "demo-gateway"}, {"demo-issuer": issuer.public_key()})
        listener = await server.start("127.0.0.1", 0, server_tls(paths["server_cert"], paths["server_key"], paths["ca"]))
        try:
            port = listener.sockets[0].getsockname()[1]
            peer = await VergeClient.connect("127.0.0.1", port, client_tls(paths["client_cert"], paths["client_key"], paths["ca"]), "localhost", paths["server_pin"])
            async with peer:
                reading = await MeterGateway(peer).read_energy(capability)
                print(f"Simulated channel {reading.channel}: {reading.value_wh} Wh (command {reading.command_id})")
        finally:
            await server.close()

if __name__ == "__main__":
    asyncio.run(main())
