from pathlib import Path
from urllib.parse import urlencode

from dotenv import load_dotenv
from flask import Flask, jsonify, request

# backend/.env AVANT create_storage() : STORAGE, POSTGRES_*… Une variable déjà définie (terminal, Docker) a priorité.
load_dotenv(Path(__file__).resolve().parent / ".env")

from Models import (
    AgentNotFoundError,
    AgentUnavailableError,
    BookingConflictError,
    BookingError,
    ShiftFullError,
    ShiftNotFoundError,
)
from Storage import create_storage

app = Flask(__name__)
app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
app.json.sort_keys = False      # garde l'ordre des champs : {"id", "shiftId", "agentId"}

# Fichier JSON ou base de données, selon la variable d'environnement STORAGE (voir Storage/__init__.py).
# L'atomicité des réservations est garantie par le stockage lui-même (Storage.book).
storage = create_storage()

# Pagination de GET available-agents
DEFAULT_PAGE_SIZE = 100
MAX_PAGE_SIZE = 1000

# Erreur métier -> code HTTP
BOOKING_ERROR_STATUS: dict[type[BookingError], int] = {
    ShiftNotFoundError: 404,
    AgentNotFoundError: 404,
    ShiftFullError: 409,
    BookingConflictError: 409,   # une autre réservation écrit au même moment : réessayer
    AgentUnavailableError: 422,
}


@app.route("/api/storage", methods=["GET"])
def get_storage():
    """Type de stockage utilisé (affiché par le frontend). Ex. {"type": "postgres", "label": "PostgreSQL", ...}"""
    return jsonify(storage.describe())


@app.route("/api/shifts/<shift_id>/available-agents", methods=["GET"])
def get_available_agents(shift_id: str):
    """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche.

    Réponse : tableau JSON, trié par id, au plus `limit` agents (défaut 100, max 1000).
    S'il y a une suite : en-têtes X-Next-Cursor et Link (rel="next") ; la page suivante
    s'obtient avec ?cursor=<X-Next-Cursor>.
    """
    try:
        limit = int(request.args.get("limit", DEFAULT_PAGE_SIZE))
    except ValueError:
        limit = 0
    if not 1 <= limit <= MAX_PAGE_SIZE:
        return jsonify({"error": f"limit doit être un entier entre 1 et {MAX_PAGE_SIZE}"}), 400
    cursor = request.args.get("cursor") or None

    shift = storage.get_shift(shift_id)
    if shift is None:
        return jsonify({"error": f"Quart introuvable : {shift_id}"}), 404

    page = storage.available_agents(shift, limit=limit, after=cursor)
    response = jsonify([agent.to_dict() for agent in page.items])
    if page.next_cursor is not None:
        next_url = f"{request.base_url}?{urlencode({'limit': limit, 'cursor': page.next_cursor})}"
        response.headers["X-Next-Cursor"] = page.next_cursor
        response.headers["Link"] = f'<{next_url}>; rel="next"'
    return response


@app.route("/api/shifts/<shift_id>/assignments", methods=["POST"])
def book_agent(shift_id: str):
    """Affecte un agent au quart. Corps : {"agentId": "agt_3"}. 201 + l'affectation créée."""
    body = request.get_json(silent=True)   # None si le corps n'est pas du JSON valide
    agent_id = body.get("agentId") if isinstance(body, dict) else None
    if not isinstance(agent_id, str) or not agent_id.strip():
        return jsonify({"error": 'Corps attendu : {"agentId": "<id de l\'agent>"}'}), 400

    try:
        assignment = storage.book(shift_id, agent_id)   # vérifie ET enregistre d'un seul bloc (atomique)
    except BookingError as e:
        return jsonify({"error": str(e)}), BOOKING_ERROR_STATUS[type(e)]   # rien n'est écrit

    return jsonify(assignment.to_dict()), 201


@app.errorhandler(500)
def internal_error(error):
    """Erreur inattendue (ex. base de données injoignable) : réponse JSON plutôt qu'une page HTML."""
    return jsonify({"error": "Erreur interne du serveur"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
