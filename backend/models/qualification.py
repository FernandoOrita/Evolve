from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class Qualification:
    """Qualification détenue par un agent (ex. GUARD_LICENSE), valide jusqu'à expires_on inclus.

    agent_id : clé du parent (Agent.id). Dans le JSON, la qualification est imbriquée dans
    l'agent et n'a pas de champ agentId : il est fourni par Agent.from_dict au chargement.
    """

    agent_id: str
    code: str
    expires_on: date

    def is_valid_on(self, day: date) -> bool:
        return day <= self.expires_on

    @classmethod
    def from_dict(cls, data: dict[str, Any], agent_id: str | None = None) -> Qualification:
        """`agent_id` vient du parent (JSON imbriqué) ; sinon on le lit dans `data` (format à plat)."""
        parent_id = agent_id if agent_id is not None else data.get("agentId")
        if parent_id is None:
            raise ValueError("Qualification sans agent : fournir agent_id ou un champ 'agentId'")
        return cls(
            agent_id=parent_id,
            code=data["code"],
            expires_on=date.fromisoformat(data["expiresOn"]),
        )

    def to_dict(self, include_agent_id: bool = False) -> dict[str, Any]:
        """Par défaut, format imbriqué (sans agentId, comme le JSON d'origine).
        include_agent_id=True : format à plat, ex. pour une ligne de table ou une API séparée."""
        result: dict[str, Any] = {"code": self.code, "expiresOn": self.expires_on.isoformat()}
        if include_agent_id:
            result = {"agentId": self.agent_id, **result}
        return result
