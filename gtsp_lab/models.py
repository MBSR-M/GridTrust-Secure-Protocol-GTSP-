"""Bounded input models for the local lab simulator."""
from __future__ import annotations

from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

Identifier = str


class Node(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Identifier = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    name: str = Field(min_length=1, max_length=80)
    type: Literal["meter", "gateway", "authority", "sensor", "attacker", "monitor"]
    x: float = Field(ge=0, le=10000, allow_inf_nan=False)
    y: float = Field(ge=0, le=10000, allow_inf_nan=False)
    capabilities: list[str] = Field(default_factory=list, max_length=24)

    @field_validator("capabilities")
    @classmethod
    def valid_capabilities(cls, values: list[str]) -> list[str]:
        if any(not value or len(value) > 80 for value in values):
            raise ValueError("capability names must contain 1–80 characters")
        return values


class Link(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Identifier = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    source: Identifier = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    target: Identifier = Field(min_length=1, max_length=80, pattern=r"^[a-zA-Z0-9_-]+$")
    transport: Literal["tcp", "udp", "serial", "rs485", "cellular", "wifi"] = "tcp"


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    nodes: list[Node] = Field(default_factory=list, max_length=80)
    links: list[Link] = Field(default_factory=list, max_length=160)

    @model_validator(mode="after")
    def valid_topology(self) -> "Scenario":
        node_ids = [node.id for node in self.nodes]
        link_ids = [link.id for link in self.links]
        if len(node_ids) != len(set(node_ids)) or len(link_ids) != len(set(link_ids)):
            raise ValueError("node and link IDs must be unique")
        ids = set(node_ids)
        for link in self.links:
            if link.source not in ids or link.target not in ids or link.source == link.target:
                raise ValueError("each link must connect two different existing nodes")
        return self


class SaveLab(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=80)
    scenario: Scenario


class RunRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scenario: Scenario
    attack: Literal["none", "replay", "expired-capability", "revoked-device"] = "none"


class Login(BaseModel):
    model_config = ConfigDict(extra="forbid")
    token: str = Field(min_length=32, max_length=256, pattern=r"^[A-Za-z0-9_-]+$")
