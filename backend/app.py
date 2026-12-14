"""Point d'entrée de l'API Flask (gunicorn -c gunicorn.conf.py app:app, ou python app.py).

Couches :
    routes/        HTTP : lit la requête, appelle un service, met la réponse en forme
    services/      cas d'usage : validation, orchestration
    repositories/  lecture / écriture du planning (JSON ou PostgreSQL, selon STORAGE)
    models/        domaine : agents, quarts, affectations, règles de disponibilité
    database/      connexion, fichier JSON, migrations (le schéma n'est PAS créé ici)
"""

from __future__ import annotations

from dataclasses import dataclass

from flask import Flask

import database  # noqa: F401  (import pour son effet : charge backend/.env AVANT de choisir le dépôt)
from repositories import ScheduleRepository, create_repository
from routes import register_routes
from services import AvailabilityService, BookingService


@dataclass(frozen=True)
class Services:
    repository: ScheduleRepository
    availability: AvailabilityService
    booking: BookingService


def create_app(repository: ScheduleRepository | None = None) -> Flask:
    """Application prête à servir. `repository` : à fournir dans les tests ; sinon choisi par STORAGE
    (en PostgreSQL, refuse de démarrer si les migrations n'ont pas été appliquées)."""
    repository = repository or create_repository()
    flask_app = Flask(__name__)
    flask_app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
    flask_app.json.sort_keys = False      # garde l'ordre des champs : {"id", "shiftId", "agentId"}
    flask_app.extensions["evolve"] = Services(
        repository=repository,
        availability=AvailabilityService(repository),
        booking=BookingService(repository),
    )
    register_routes(flask_app)
    return flask_app


app = create_app()
repository = app.extensions["evolve"].repository


if __name__ == "__main__":
    app.run(debug=True, port=5000)
