"""Traduction des erreurs en réponses HTTP JSON : le seul endroit qui connaît les codes de statut."""

from __future__ import annotations

from flask import Flask, jsonify

from models import (
    AgentNotFoundError,
    AgentUnavailableError,
    BookingConflictError,
    BookingError,
    ShiftFullError,
    ShiftNotFoundError,
)
from services import InvalidRequestError

# Erreur métier -> code HTTP
BOOKING_ERROR_STATUS: dict[type[BookingError], int] = {
    ShiftNotFoundError: 404,
    AgentNotFoundError: 404,
    ShiftFullError: 409,
    BookingConflictError: 409,   # une autre réservation écrit au même moment : réessayer
    AgentUnavailableError: 422,
}


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(InvalidRequestError)
    def invalid_request(error: InvalidRequestError):
        return jsonify({"error": str(error)}), 400

    @app.errorhandler(BookingError)
    def booking_refused(error: BookingError):
        return jsonify({"error": str(error)}), BOOKING_ERROR_STATUS[type(error)]   # rien n'est écrit

    @app.errorhandler(500)
    def internal_error(error):
        """Erreur inattendue (ex. base de données injoignable) : réponse JSON plutôt qu'une page HTML."""
        return jsonify({"error": "Erreur interne du serveur"}), 500
