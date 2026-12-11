from flask import Flask, jsonify

from Utils.json import JsonData

app = Flask(__name__)
app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON


@app.route("/api/shifts/<shift_id>/available-agents", methods=["GET"])
def get_available_agents(shift_id: str):
    """Agents qualifiés, non affectés à ce quart et sans autre quart qui le chevauche."""
    schedule = JsonData.load()   # relu à chaque appel : une modification de data.json est prise en compte

    shift = schedule.get_shift(shift_id)
    if shift is None:
        return jsonify({"error": f"Quart introuvable : {shift_id}"}), 404

    agents = schedule.available_agents(shift_id)
    return jsonify( [agent.to_available_agent_dto() for agent in agents])


if __name__ == "__main__":
    app.run(debug=True, port=5000)
