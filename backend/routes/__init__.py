"""Routes HTTP (Flask) : lisent la requête, appellent un service, mettent la réponse en forme."""

from __future__ import annotations

from flask import Flask

from . import shifts, storage
from .errors import BOOKING_ERROR_STATUS, register_error_handlers


def register_routes(app: Flask) -> None:
    app.register_blueprint(storage.bp)
    app.register_blueprint(shifts.bp)
    register_error_handlers(app)


__all__ = ["BOOKING_ERROR_STATUS", "register_routes"]
