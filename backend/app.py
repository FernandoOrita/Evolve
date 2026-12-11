import threading

from flask import Flask, jsonify, request

from Models import (
    AgentNotFoundError,
    AgentUnavailableError,
    BookingError,
    ShiftFullError,
    ShiftNotFoundError,
)
from Utils.json import JsonData

app = Flask(__name__)
app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
app.json.sort_keys = False      # garde l'ordre des champs : {"id", "shiftId", "agentId"}

# Le serveur Flask traite les requêtes dans plusieurs threads : sans verrou, deux réservations
# simultanées pourraient lire le même data.json et la seconde écraserait la première.
_data_lock = threading.Lock()

# Erreur métier -> code HTTP
BOOKING_ERROR_STATUS: dict[type[BookingError], int] = {
    ShiftNotFoundError: 404,
    AgentNotFoundError: 404,
    ShiftFullError: 409,
    AgentUnavailableError: 422,
}


@app.route("/api/shifts/<shift_id>/available-agents", methods=["GET"])
def get_available_agents(shift_id: str):
    """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche."""
    schedule = JsonData.load()   # relu à chaque appel : une modification de data.json est prise en compte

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
        schedule = JsonData.load()
        try:
            assignment = schedule.book(shift_id, agent_id)
        except BookingError as e:
            return jsonify({"error": str(e)}), BOOKING_ERROR_STATUS[type(e)]   # rien n'est écrit
        JsonData.save(schedule)

    return jsonify(assignment.to_dict()), 201


if __name__ == "__main__":
    app.run(debug=True, port=5000)
