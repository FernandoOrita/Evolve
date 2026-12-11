from flask import Flask, jsonify, request
import threading

from Models import (
    AgentNotFoundError,
    AgentUnavailableError,
    BookingError,
    ShiftFullError,
    ShiftNotFoundError,
)
from Storage import create_storage

app = Flask(__name__)
app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
app.json.sort_keys = False      # garde l'ordre des champs : {"id", "shiftId", "agentId"}

# Fichier JSON ou base de données, selon la variable d'environnement STORAGE (voir Storage/__init__.py)
storage = create_storage()

# Le serveur traite les requêtes dans plusieurs threads : sans verrou, deux réservations
# simultanées pourraient lire le même état et la seconde passerait alors que le quart est plein.
# (Un seul processus : gunicorn est lancé avec --workers 1 et plusieurs threads.)
_data_lock = threading.Lock()

# Erreur métier -> code HTTP
BOOKING_ERROR_STATUS: dict[type[BookingError], int] = {
    ShiftNotFoundError: 404,
    AgentNotFoundError: 404,
    ShiftFullError: 409,
    AgentUnavailableError: 422,
}


@app.route("/api/storage", methods=["GET"])
def get_storage():
    """Type de stockage utilisé (affiché par le frontend). Ex. {"type": "postgres", "label": "PostgreSQL", ...}"""
    return jsonify(storage.describe())


@app.route("/api/shifts/<shift_id>/available-agents", methods=["GET"])
def get_available_agents(shift_id: str):
    """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche."""
    schedule = storage.load()   # relu à chaque appel : une réservation est visible tout de suite

    shift = schedule.get_shift(shift_id)
    if shift is None:
        return jsonify({"error": f"Quart introuvable : {shift_id}"}), 404

    agents = schedule.available_agents(shift_id)
    return jsonify( [agent.to_available_agent_dto() for agent in agents])


@app.route("/api/shifts/<shift_id>/assignments", methods=["POST"])
def book_agent(shift_id: str):
    """Affecte un agent au quart. Corps : {"agentId": "agt_3"}. 201 + l'affectation créée."""
    body = request.get_json(silent=True)   # None si le corps n'est pas du JSON valide
    agent_id = body.get("agentId") if isinstance(body, dict) else None
    if not isinstance(agent_id, str) or not agent_id.strip():
        return jsonify({"error": 'Corps attendu : {"agentId": "<id de l\'agent>"}'}), 400

    with _data_lock:   # lecture + vérification + écriture d'un seul bloc
        schedule = storage.load()
        try:
            assignment = schedule.book(shift_id, agent_id)
        except BookingError as e:
            return jsonify({"error": str(e)}), BOOKING_ERROR_STATUS[type(e)]   # rien n'est écrit
        storage.add_assignment(assignment)

    return jsonify(assignment.to_dict()), 201


@app.errorhandler(500)
def internal_error(error):
    """Erreur inattendue (ex. base de données injoignable) : réponse JSON plutôt qu'une page HTML."""
    return jsonify({"error": "Erreur interne du serveur"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
