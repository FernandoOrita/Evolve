"""Pagination de GET available-agents et 409 quand une autre réservation est en cours."""

from __future__ import annotations

import json

import pytest

import app as app_module
from app import app
from models import BookingConflictError

pytestmark = pytest.mark.integration


@pytest.fixture
def client(tmp_path, monkeypatch):
    fichier = tmp_path / "data.json"
    fichier.write_text(json.dumps({
        "agents": [{"id": f"agt_{i}", "name": f"Agent {i}", "qualifications": []} for i in range(1, 6)],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": [], "headcount": 5}],
        "assignments": [],
    }), encoding="utf-8")
    monkeypatch.setenv("DATA_FILE", str(fichier))
    app.config["TESTING"] = True
    return app.test_client()


def ids(response) -> list[str]:
    return [a["id"] for a in response.get_json()]


def test_sans_parametre_tout_tient_dans_une_page(client):
    response = client.get("/api/shifts/s1/available-agents")

    assert ids(response) == ["agt_1", "agt_2", "agt_3", "agt_4", "agt_5"]
    assert "X-Next-Cursor" not in response.headers


def test_parcours_page_par_page(client):
    page1 = client.get("/api/shifts/s1/available-agents?limit=2")
    page2 = client.get(f"/api/shifts/s1/available-agents?limit=2&cursor={page1.headers['X-Next-Cursor']}")
    page3 = client.get(f"/api/shifts/s1/available-agents?limit=2&cursor={page2.headers['X-Next-Cursor']}")

    assert (ids(page1), ids(page2), ids(page3)) == (["agt_1", "agt_2"], ["agt_3", "agt_4"], ["agt_5"])
    assert 'rel="next"' in page1.headers["Link"] and "cursor=agt_2" in page1.headers["Link"]
    assert "X-Next-Cursor" not in page3.headers


def test_cors_autorise_frontend_localhost_et_expose_le_curseur(client):
    response = client.get(
        "/api/shifts/s1/available-agents?limit=2",
        headers={"Origin": "http://localhost:5173"},
    )

    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"
    assert "X-Next-Cursor" in response.headers["Access-Control-Expose-Headers"]


def test_cors_preflight_autorise_le_post_et_le_header_tenant(client):
    response = client.options(
        "/api/shifts/s1/assignments",
        headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type,x-tenant-id",
        },
    )

    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:8080"
    assert "POST" in response.headers["Access-Control-Allow-Methods"]
    allowed_headers = response.headers["Access-Control-Allow-Headers"].lower()
    assert "content-type" in allowed_headers
    assert "x-tenant-id" in allowed_headers


def test_cors_refuse_une_origine_non_configuree(client):
    response = client.get(
        "/api/storage",
        headers={"Origin": "https://example.com"},
    )

    assert "Access-Control-Allow-Origin" not in response.headers


@pytest.mark.parametrize("limit", ["0", "-1", "1001", "abc"])
def test_limit_invalide_retourne_400(client, limit):
    assert client.get(f"/api/shifts/s1/available-agents?limit={limit}").status_code == 400


def test_reservation_concurrente_retourne_409(client, monkeypatch):
    def en_cours(shift_id, agent_id):
        raise BookingConflictError("Une autre réservation est en cours d'enregistrement : réessayez")

    monkeypatch.setattr(app_module.repository, "book", en_cours)
    response = client.post("/api/shifts/s1/assignments", json={"agentId": "agt_1"})

    assert response.status_code == 409
    assert "réessayez" in response.get_json()["error"]
