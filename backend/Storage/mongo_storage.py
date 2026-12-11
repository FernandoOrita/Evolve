"""Stockage MongoDB : un document par agent / quart / affectation, au même format que le JSON.

Les qualifications restent imbriquées dans l'agent, comme dans data.json.
"""

from __future__ import annotations

from typing import Any

from pymongo import ASCENDING, MongoClient

from Models import Assignment, Schedule

from .base import LoadAllStorage

COLLECTIONS = ("agents", "shifts", "assignments")


def to_doc(data: dict[str, Any], position: int) -> dict[str, Any]:
    return {"_id": data["id"], "position": position, **data}


def from_doc(doc: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in doc.items() if k not in ("_id", "position")}


class MongoStorage(LoadAllStorage):
    kind = "mongodb"
    label = "MongoDB"

    def __init__(self, url: str, database: str) -> None:
        super().__init__()
        self.client: MongoClient = MongoClient(url, serverSelectionTimeoutMS=5000, tz_aware=True)
        self.db = self.client[database]
        self.database = database
        for name in COLLECTIONS:
            self.db[name].create_index([("position", ASCENDING)])

    def load(self) -> Schedule:
        data = {name: [from_doc(d) for d in self.db[name].find().sort("position", ASCENDING)] for name in COLLECTIONS}
        return Schedule.from_dict(data)

    def add_assignment(self, assignment: Assignment) -> None:
        last = self.db.assignments.find_one(sort=[("position", -1)])
        position = (last["position"] + 1) if last else 0
        self.db.assignments.insert_one(to_doc(assignment.to_dict(), position))

    def replace_all(self, schedule: Schedule) -> None:
        data = schedule.to_dict()
        for name in COLLECTIONS:
            self.db[name].delete_many({})
            if data[name]:
                self.db[name].insert_many([to_doc(item, i) for i, item in enumerate(data[name])])

    def is_empty(self) -> bool:
        return self.db.agents.count_documents({}) == 0 and self.db.shifts.count_documents({}) == 0

    def location(self) -> str:
        host, port = self.client.address or ("?", 0)
        return f"{host}:{port}/{self.database}"
