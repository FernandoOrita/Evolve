"""Stockage dans un fichier JSON (DATA_FILE) : le comportement d'origine."""

from __future__ import annotations

from Models import Assignment, Schedule
from Utils.json import JsonData

from .base import LoadAllStorage


class JsonStorage(LoadAllStorage):
    kind = "json"
    label = "Fichier JSON"

    def load(self) -> Schedule:
        return JsonData.load()   # relu à chaque appel : une modification du fichier est prise en compte

    def add_assignment(self, assignment: Assignment) -> None:
        schedule = JsonData.load()
        schedule.assignments.append(assignment)
        JsonData.save(schedule)

    def replace_all(self, schedule: Schedule) -> None:
        JsonData.data_path().parent.mkdir(parents=True, exist_ok=True)
        JsonData.save(schedule)

    def is_empty(self) -> bool:
        path = JsonData.data_path()
        if not path.is_file() or path.stat().st_size == 0:
            return True
        schedule = JsonData.load()
        return not schedule.agents and not schedule.shifts

    def location(self) -> str:
        return str(JsonData.data_path())
