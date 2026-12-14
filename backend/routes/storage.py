"""Route d'information : quel stockage l'API utilise (affiché par le frontend)."""

from __future__ import annotations

from flask import Blueprint, current_app, jsonify

bp = Blueprint("storage", __name__, url_prefix="/api")


@bp.get("/storage")
def get_storage():
    """Ex. {"type": "postgres", "label": "PostgreSQL", "location": "...", "atomicity": "..."}"""
    return jsonify(current_app.extensions["evolve"].repository.describe())
