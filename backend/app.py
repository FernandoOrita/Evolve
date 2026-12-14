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
import os

from flask import Flask, g, request
from flask_cors import CORS

import database  # noqa: F401  (import pour son effet : charge backend/.env AVANT de choisir le dépôt)
from database import request_schema
from repositories import ScheduleRepository, create_repository
from routes import register_routes
from services import AvailabilityService, BookingService, InvalidRequestError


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
    cors_origins = os.environ.get(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:8080,http://127.0.0.1:8080",
    )
    CORS(
        flask_app,
        resources={
            r"/api/*": {
                "origins": [origin.strip() for origin in cors_origins.split(",") if origin.strip()],
                "methods": ["GET", "POST", "OPTIONS"],
                "allow_headers": ["Content-Type", "X-Tenant-ID"],
                "expose_headers": ["X-Next-Cursor"],
            }
        },
    )
    flask_app.json.ensure_ascii = False   # accents lisibles dans les réponses JSON
    flask_app.json.sort_keys = False      # garde l'ordre des champs : {"id", "shiftId", "agentId"}
    flask_app.extensions["evolve"] = Services(
        repository=repository,
        availability=AvailabilityService(repository),
        booking=BookingService(repository),
    )

    if repository.kind == "postgres":
        from repositories.postgres_repository import PostgresRepository

        if not isinstance(repository, PostgresRepository):
            raise TypeError("Le stockage postgres doit utiliser PostgresRepository")

        @flask_app.before_request
        def select_tenant():
            try:
                schema = request_schema(request.headers.get("X-Tenant-ID"))
            except ValueError as error:
                raise InvalidRequestError(str(error)) from error
            g.tenant_schema_token = repository.set_request_schema(schema)

        @flask_app.teardown_request
        def reset_tenant(_error):
            token = g.pop("tenant_schema_token", None)
            if token is not None:
                repository.reset_request_schema(token)

    else:

        @flask_app.before_request
        def reject_tenant_header():
            if request.headers.get("X-Tenant-ID") is not None:
                raise InvalidRequestError("X-Tenant-ID est disponible uniquement avec STORAGE=postgres")

    register_routes(flask_app)
    return flask_app


app = create_app()
repository = app.extensions["evolve"].repository


if __name__ == "__main__":
    app.run(debug=True, port=5000)
