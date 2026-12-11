"""Modèles du domaine : agents, qualifications, quarts et affectations.

Usage :
    from Models import Schedule
    schedule = Schedule.from_dict(request.get_json())
"""

from .agent import Agent
from .assignment import Assignment
from .errors import (
    AgentNotFoundError,
    AgentUnavailableError,
    BookingError,
    ShiftFullError,
    ShiftNotFoundError,
)
from .qualification import Qualification
from .schedule import Schedule
from .shift import Shift

__all__ = [
    "Agent",
    "AgentNotFoundError",
    "AgentUnavailableError",
    "Assignment",
    "BookingError",
    "Qualification",
    "Schedule",
    "Shift",
    "ShiftFullError",
    "ShiftNotFoundError",
]
