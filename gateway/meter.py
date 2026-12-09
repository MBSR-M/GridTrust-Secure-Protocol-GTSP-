"""A narrow meter-read adapter for the VERGE TCP proof of concept.

This example does not implement metrology, trusted measurement evidence, retries,
network admission control, or a production gateway.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol
from uuid import uuid4


class CommandPeer(Protocol):
    async def execute(self, command_id: str, operation: str, parameters: dict[str, Any],
                      capability: dict[str, Any], timeout: float = 10) -> dict[str, Any]: ...


@dataclass(frozen=True)
class MeterReading:
    channel: int
    value_wh: int
    command_id: str


class GatewayError(Exception):
    """Peer returned an invalid or unsuccessful response."""


class MeterGateway:
    """Translate a local read into a scoped protocol operation over an existing peer.

    Callers own the authenticated connection and capability lifecycle. No automatic
    retry is attempted; a timeout leaves the request outcome uncertain.
    """
    def __init__(self, peer: CommandPeer) -> None:
        self._peer = peer

    async def read_energy(self, capability: dict[str, Any], channel: int = 1,
                          timeout: float = 10) -> MeterReading:
        if type(channel) is not int or channel != 1:
            raise ValueError("this demo supports channel 1 only")
        if timeout <= 0:
            raise ValueError("timeout must be positive")
        command_id = str(uuid4())
        response = await self._peer.execute(command_id, "meter.read", {"channel": channel}, capability, timeout)
        if not isinstance(response, dict) or response.get("status") != "ok" or response.get("command_id") != command_id:
            raise GatewayError("invalid response")
        result = response.get("result")
        if not isinstance(result, dict) or set(result) != {"channel", "value", "unit"}:
            raise GatewayError("invalid reading")
        if type(result["channel"]) is not int or result["channel"] != channel or type(result["value"]) is not int or result["unit"] != "Wh":
            raise GatewayError("invalid reading")
        return MeterReading(channel=channel, value_wh=result["value"], command_id=command_id)
