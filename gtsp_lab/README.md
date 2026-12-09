# GridTrust Protocol Lab

GTSP Lab is a **local, single-user teaching prototype**. It models a meter, a gateway, a trust authority, links and security decisions without sending traffic to devices or networks. Its results are explanatory simulation outputs: there is no GTSP handshake, encryption, signature, signed receipt, device attestation or actual replay test in this lab. Do not enter real keys or credentials into scenarios.

## Run on Windows

In PowerShell at the repository root with Python 3.10+:

```powershell
.\.venv\Scripts\Activate.ps1
python -m pip install -e .
python -m gtsp_lab
```

Visit http://127.0.0.1:8765/ and enter the temporary access token printed in the terminal. The token is randomly regenerated each time the server starts. Keep the terminal open; use Ctrl+C to stop the server. The app listens only on loopback, and the scenario database is stored in `.gtsp-lab/labs.sqlite3` under the directory from which it is started. The app does not expose the existing control-plane database.

## Try the sample

1. The canvas starts with a simulated meter, gateway and trust authority. Drag a node, add a component from the left, or use the link tool to connect two nodes.
2. Select a node or link to edit its name, modeled capabilities or transport label. Changes are only simulation data.
3. Select **Run simulation**. Open the **Event timeline**, **Message inspector** and **Test results** tabs to inspect the modeled output.
4. In **Lab overview**, choose **Replay attempt**, **Expired capability** or **Revoked device** and run again. Rejections are simulation rules, not evidence that a real implementation resisted an attack.
5. Use **Save lab** and **Load selected lab** to store/retrieve the topology locally. **Export** downloads a JSON report containing the scenario and latest simulated run.

The local demo supports at most 80 nodes, 160 links and 100 saved labs. It uses a temporary single-user login token and basic local request checks, not production identity, tenant isolation or RBAC. A saved scenario may contain entered names and configuration: avoid sensitive information. There is no real-time streaming, production audit, device SDK integration, device wizard, scenario import, PDF export, Docker deployment or enterprise multi-user functionality yet. The product requirements document describes those future capabilities separately.

## Tests

```powershell
python -m pip install -e ".[test]"
python -m unittest discover -s tests -p test_lab.py -v
```

These tests verify the simulator and local API; they do not establish protocol security. Independent security, accessibility and interoperability review remains necessary.
