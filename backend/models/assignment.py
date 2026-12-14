from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Assignment:
    """Affectation d'un agent à un quart."""

    id: str
    shift_id: str
    agent_id: str

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Assignment:
        return cls(id=data["id"], shift_id=data["shiftId"], agent_id=data["agentId"])

    def to_dict(self) -> dict[str, Any]:
        return {"id": self.id, "shiftId": self.shift_id, "agentId": self.agent_id}
