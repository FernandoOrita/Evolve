"""Tests d'INTÉGRATION de POST /api/shifts/{id}/assignments.

Chaque test travaille sur une COPIE de tests/fixtures/data.json dans un dossier temporaire :
les réservations écrivent dans le fichier, la fixture d'origine n'est jamais modifiée.
"""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from app import app

pytestmark = pytest.mark.integration

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"


@pytest.fixture
def data_file(tmp_path, monkeypatch) -> Path:
    fichier = tmp_path / "data.json"
    shutil.copy(FIXTURE, fichier)
    monkeypatch.setenv("DATA_FILE", str(fichier))
    return fichier


@pytest.fixture
def client(data_file):
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def book(client, shift_id: str, agent_id: str):
    return client.post(f"/api/shifts/{shift_id}/assignments", json={"agentId": agent_id})


def assignments_on_disk(data_file: Path) -> list[dict]:
    return json.loads(data_file.read_text(encoding="utf-8"))["assignments"]


# --- Succès -------------------------------------------------------------------------------

def test_reserver_marc_sur_shf_2_retourne_201(client):
    response = book(client, "shf_2", "agt_3")

    assert response.status_code == 201
    assert response.get_json() == {"id": "asg_2", "shiftId": "shf_2", "agentId": "agt_3"}


def test_la_reservation_est_ecrite_dans_data_json(client, data_file):
    book(client, "shf_2", "agt_3")

    assert assignments_on_disk(data_file) == [
        {"id": "asg_1", "shiftId": "shf_1", "agentId": "agt_1"},
        {"id": "asg_2", "shiftId": "shf_2", "agentId": "agt_3"},
    ]


def test_get_reflete_la_reservation_immediatement(client):
    avant = client.get("/api/shifts/shf_2/available-agents").get_json()
    assert avant == [{"id": "agt_3", "name": "Marc Tremblay"}]

    book(client, "shf_2", "agt_3")

    # Marc n'est plus libre ni pour shf_2 (il y est) ni pour shf_1 (qui chevauche shf_2)
    assert client.get("/api/shifts/shf_2/available-agents").get_json() == []
    assert client.get("/api/shifts/shf_1/available-agents").get_json() == []


def test_deux_reservations_successives_ont_des_ids_differents(client_multi):
    premiere = book(client_multi, "s1", "a1").get_json()
    seconde = book(client_multi, "s1", "a2").get_json()

    assert (premiere["id"], seconde["id"]) == ("asg_1", "asg_2")


# --- Refus : la réponse d'erreur et data.json inchangé ------------------------------------

@pytest.mark.parametrize(
    ("shift_id", "agent_id", "status"),
    [
        ("shf_inconnu", "agt_3", 404),
        ("shf_2", "agt_inconnu", 404),
        ("shf_2", "agt_1", 422),   # Jordan : pas de CROWD_CONTROL
        ("shf_1", "agt_2", 422),   # Priya : licence expirée
        ("shf_1", "agt_1", 422),   # Jordan : déjà affecté à shf_1
    ],
)
def test_refus_n_ecrit_rien(client, data_file, shift_id, agent_id, status):
    avant = data_file.read_bytes()

    response = book(client, shift_id, agent_id)

    assert response.status_code == status
    assert "error" in response.get_json()
    assert data_file.read_bytes() == avant


def test_agent_deja_reserve_sur_un_quart_qui_chevauche_retourne_422(client, data_file):
    assert book(client, "shf_1", "agt_3").status_code == 201
    avant = data_file.read_bytes()

    response = book(client, "shf_2", "agt_3")

    assert response.status_code == 422
    assert "chevauche" in response.get_json()["error"]
    assert data_file.read_bytes() == avant


def test_quart_complet_retourne_409(client_multi, data_file):
    assert book(client_multi, "s1", "a1").status_code == 201
    assert book(client_multi, "s1", "a2").status_code == 201   # headcount 2 atteint
    avant = data_file.read_bytes()

    response = book(client_multi, "s1", "a3")   # a3 est qualifié et libre, mais il n'y a plus de place

    assert response.status_code == 409
    assert data_file.read_bytes() == avant


@pytest.mark.parametrize(
    "kwargs",
    [
        {},                                                         # pas de corps
        {"data": "pas du json", "content_type": "application/json"},
        {"json": {}},                                               # agentId manquant
        {"json": {"agentId": 3}},                                   # mauvais type
        {"json": {"agentId": "  "}},                                # vide
        {"json": ["agt_3"]},                                        # pas un objet
    ],
)
def test_corps_invalide_retourne_400(client, data_file, kwargs):
    avant = data_file.read_bytes()

    response = client.post("/api/shifts/shf_2/assignments", **kwargs)

    assert response.status_code == 400
    assert data_file.read_bytes() == avant


def test_get_sur_assignments_retourne_405(client):
    assert client.get("/api/shifts/shf_2/assignments").status_code == 405


# --- Données sur mesure : un quart à 2 places et 3 agents libres --------------------------

@pytest.fixture
def client_multi(data_file):
    agent = lambda i: {"id": f"a{i}", "name": f"Agent {i}", "qualifications": []}  # noqa: E731
    data_file.write_text(json.dumps({
        "agents": [agent(1), agent(2), agent(3)],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": [], "headcount": 2}],
        "assignments": [],
    }), encoding="utf-8")
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c
