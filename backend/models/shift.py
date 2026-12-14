from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any


def parse_utc(value: str) -> datetime:
    """ISO 8601 -> datetime avec fuseau. Python 3.10 ne comprend pas le suffixe « Z » : on le remplace."""
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def format_utc(value: datetime) -> str:
    return value.isoformat().replace("+00:00", "Z")


@dataclass
class Shift:
    """Quart de travail sur un site, avec les qualifications exigées et le nombre d'agents requis."""

    id: str
    site: str
    start: datetime
    end: datetime
    required_qualifications: list[str] = field(default_factory=list)
    headcount: int = 1

    def __post_init__(self) -> None:
        if self.end <= self.start:
            raise ValueError(f"Quart {self.id} : la fin doit être après le début")
        if self.headcount < 1:
            raise ValueError(f"Quart {self.id} : headcount doit être au moins 1")

    @property
    def duration(self) -> timedelta:
        return self.end - self.start

    def overlaps(self, other: Shift) -> bool:
        """True si les deux quarts se chevauchent dans le temps (un agent ne peut pas faire les deux)."""
        return self.start < other.end and other.start < self.end

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Shift:
        return cls(
            id=data["id"],
            site=data["site"],
            start=parse_utc(data["start"]),
            end=parse_utc(data["end"]),
            required_qualifications=list(data.get("requiredQualifications", [])),
            headcount=int(data.get("headcount", 1)),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.id,
            "site": self.site,
            "start": format_utc(self.start),
            "end": format_utc(self.end),
            "requiredQualifications": list(self.required_qualifications),
            "headcount": self.headcount,
        }
