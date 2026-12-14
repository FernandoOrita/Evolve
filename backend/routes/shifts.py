"""Routes des quarts : agents disponibles (GET) et affectation d'un agent (POST)."""

from __future__ import annotations

from urllib.parse import urlencode

from flask import Blueprint, current_app, jsonify, request

from services import DEFAULT_PAGE_SIZE, AvailabilityService, BookingService

bp = Blueprint("shifts", __name__, url_prefix="/api/shifts")


def availability() -> AvailabilityService:
    return current_app.extensions["evolve"].availability


def booking() -> BookingService:
    return current_app.extensions["evolve"].booking


@bp.get("/<shift_id>/available-agents")
def get_available_agents(shift_id: str):
    """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche.

    Réponse : tableau JSON, trié par id, au plus `limit` agents (défaut 100, max 1000).
    S'il y a une suite : en-têtes X-Next-Cursor et Link (rel="next") ; la page suivante
    s'obtient avec ?cursor=<X-Next-Cursor>.
    """
    try:
        limit = int(request.args.get("limit", DEFAULT_PAGE_SIZE))
    except ValueError:
        limit = 0   # refusé par le service (400)
    page = availability().available_agents(shift_id, limit=limit, cursor=request.args.get("cursor"))

    response = jsonify([agent.to_dict() for agent in page.items])
    if page.next_cursor is not None:
        next_url = f"{request.base_url}?{urlencode({'limit': limit, 'cursor': page.next_cursor})}"
        response.headers["X-Next-Cursor"] = page.next_cursor
        response.headers["Link"] = f'<{next_url}>; rel="next"'
    return response


@bp.post("/<shift_id>/assignments")
def book_agent(shift_id: str):
    """Affecte un agent au quart. Corps : {"agentId": "agt_3"}. 201 + l'affectation créée."""
    body = request.get_json(silent=True)   # None si le corps n'est pas du JSON valide
    agent_id = body.get("agentId") if isinstance(body, dict) else None
    assignment = booking().book(shift_id, agent_id)   # vérifie ET enregistre d'un seul bloc (atomique)
    return jsonify(assignment.to_dict()), 201
