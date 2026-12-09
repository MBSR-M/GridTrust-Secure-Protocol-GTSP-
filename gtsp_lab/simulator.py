"""Deterministic, in-process instructional model; never sends network traffic."""
from __future__ import annotations

from .models import RunRequest


def run(request: RunRequest) -> dict:
    """Evaluate a small ruleset, not a cryptographic protocol or actual attack."""
    scenario = request.scenario
    events: list[dict[str, str]] = []
    results: list[dict[str, str]] = []

    def event(step: str, status: str, detail: str) -> None:
        events.append({"step": step, "status": status, "detail": detail})

    meters = [n for n in scenario.nodes if n.type == "meter"]
    gateways = [n for n in scenario.nodes if n.type == "gateway"]
    authorities = [n for n in scenario.nodes if n.type == "authority"]
    event("Topology", "info", "Checking for a meter, gateway, authority and a direct simulated link.")
    if not meters or not gateways or not authorities:
        missing = ", ".join(name for name, present in (("meter", meters), ("gateway", gateways), ("authority", authorities)) if not present)
        detail = f"Add required node types: {missing}."
        event("Topology", "failed", detail)
        results.append({"name": "Topology", "status": "failed", "expected": "Meter, gateway and authority", "actual": detail})
        return {"simulated": True, "status": "failed", "summary": "Topology is incomplete.", "events": events, "results": results, "message": None}
    meter, gateway = meters[0], gateways[0]
    connected = any({link.source, link.target} == {meter.id, gateway.id} for link in scenario.links)
    if not connected:
        detail = "Connect the first gateway directly to the first meter."
        event("Link", "failed", detail)
        results.append({"name": "Link", "status": "failed", "expected": "A direct meter–gateway link", "actual": detail})
        return {"simulated": True, "status": "failed", "summary": "No meter-to-gateway link.", "events": events, "results": results, "message": None}
    event("Session", "info", "Model assumes a trust session; no TLS handshake or cryptography is performed.")
    capability = "meter.read" in gateway.capabilities or "meter.read.instantaneous" in gateway.capabilities
    if not capability:
        detail = "Gateway lacks the simulated meter.read capability."
        event("Authorization", "failed", detail)
        results.append({"name": "Authorization", "status": "failed", "expected": "Gateway has meter.read", "actual": detail})
        return {"simulated": True, "status": "failed", "summary": "Capability check failed.", "events": events, "results": results, "message": None}
    if request.attack == "expired-capability":
        event("Capability", "blocked", "Injected expiry flag: the model rejects the simulated request.")
        results.append({"name": "Expired capability", "status": "passed", "expected": "Reject", "actual": "Simulated rejection"})
        summary = "Simulated expired capability rejected."
    elif request.attack == "revoked-device":
        event("Trust", "blocked", "Injected revocation flag: the model rejects the simulated device.")
        results.append({"name": "Revoked device", "status": "passed", "expected": "Reject", "actual": "Simulated rejection"})
        summary = "Simulated revoked device rejected."
    else:
        event("Capability", "passed", "Gateway has an allowed simulated read capability.")
        event("Command", "passed", "Simulated meter.read returned a fixed reading of 42 Wh.")
        event("Audit", "info", "Generated an in-memory simulation event; no signed receipt or audit chain.")
        results.append({"name": "Read command", "status": "passed", "expected": "42 Wh simulated", "actual": "42 Wh simulated"})
        if request.attack == "replay":
            event("Replay", "blocked", "Duplicate request is rejected by a simulation rule; no real replay state is tested.")
            results.append({"name": "Replay rejection", "status": "passed", "expected": "Reject duplicate", "actual": "Simulated rejection"})
            summary = "Simulated duplicate rejected."
        else:
            summary = "Simulated read completed."
    rejected = request.attack in ("expired-capability", "revoked-device")
    message = {"sender": gateway.name, "receiver": meter.name, "operation": "meter.read", "value": None if rejected else 42, "unit": "Wh", "encoding": "Illustrative only", "encrypted": False, "simulated": True}
    return {"simulated": True, "status": "passed", "summary": summary, "events": events, "results": results, "message": message}
