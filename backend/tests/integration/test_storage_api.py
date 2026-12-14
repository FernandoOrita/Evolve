"""GET /api/storage : le frontend affiche le type de stockage utilisé."""

from __future__ import annotations

import pytest

from app import app

pytestmark = pytest.mark.integration


def test_storage_retourne_le_type_json():
    app.config["TESTING"] = True
    response = app.test_client().get("/api/storage")

    assert response.status_code == 200
    body = response.get_json()
    assert body["type"] == "json"
    assert body["label"] == "Fichier JSON"
    assert body["tenant"] is None
    assert body["location"].endswith(".json")
    assert "verrou" in body["atomicity"]
