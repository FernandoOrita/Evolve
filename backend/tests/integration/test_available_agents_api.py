"""Tests d'INTÉGRATION : la vraie route Flask + la lecture du fichier JSON + les modèles.

On appelle l'API comme un client HTTP (sans démarrer de serveur) avec le client de test de Flask.
Les données viennent de tests/fixtures/data.json, une copie figée : modifier data.json
pendant le développement ne casse pas les tests.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app import app

pytestmark = pytest.mark.integration

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"


@pytest.fixture
def client(monkeypatch):
    # DATA_FILE est relu à chaque appel par JsonData : on le pointe vers les données de test
    monkeypatch.setenv("DATA_FILE", str(FIXTURE))
    app.config["TESTING"] = True   # les erreurs remontent dans le test au lieu d'une page 500
    with app.test_client() as c:
        yield c


@pytest.fixture
def client_avec_donnees(tmp_path, monkeypatch):
    """Fabrique un client sur des données sur mesure, écrites dans un fichier temporaire."""
    def _fabriquer(data: dict):
        fichier = tmp_path / "data.json"
        fichier.write_text(json.dumps(data), encoding="utf-8")
        monkeypatch.setenv("DATA_FILE", str(fichier))
        app.config["TESTING"] = True
        return app.test_client()
    return _fabriquer


# --- Le scénario de l'énoncé --------------------------------------------------------------

def test_shf_2_retourne_seulement_marc(client):
    response = client.get("/api/shifts/shf_2/available-agents")

    assert response.status_code == 200
    assert response.is_json
    assert response.get_json() == [{"id": "agt_3", "name": "Marc Tremblay"}]


def test_shf_1_retourne_seulement_marc(client):
    response = client.get("/api/shifts/shf_1/available-agents")

    assert response.status_code == 200
    assert response.get_json() == [{"id": "agt_3", "name": "Marc Tremblay"}]


def test_la_reponse_ne_contient_pas_les_qualifications(client):
    agents = client.get("/api/shifts/shf_1/available-agents").get_json()
    assert all(set(agent) == {"id", "name"} for agent in agents)


# --- Erreurs et cas limites ---------------------------------------------------------------

def test_quart_inconnu_retourne_404(client):
    response = client.get("/api/shifts/shf_inconnu/available-agents")

    assert response.status_code == 404
    assert response.get_json() == {"error": "Quart introuvable : shf_inconnu"}


def test_mauvaise_methode_retourne_405(client):
    assert client.post("/api/shifts/shf_1/available-agents").status_code == 405


def test_aucun_agent_disponible_retourne_liste_vide(client_avec_donnees):
    client = client_avec_donnees({
        "agents": [{"id": "a1", "name": "Sans licence", "qualifications": []}],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": ["GUARD_LICENSE"], "headcount": 1}],
        "assignments": [],
    })
    response = client.get("/api/shifts/s1/available-agents")

    assert response.status_code == 200
    assert response.get_json() == []


def test_quart_sans_qualification_accepte_tout_le_monde_sauf_les_occupes(client_avec_donnees):
    client = client_avec_donnees({
        "agents": [
            {"id": "a1", "name": "Libre", "qualifications": []},
            {"id": "a2", "name": "Occupé", "qualifications": []},
        ],
        "shifts": [
            {"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
             "requiredQualifications": [], "headcount": 2},
            {"id": "s2", "site": "Y", "start": "2026-09-16T05:00:00Z", "end": "2026-09-16T09:00:00Z",
             "requiredQualifications": [], "headcount": 1},
        ],
        "assignments": [{"id": "asg_1", "shiftId": "s2", "agentId": "a2"}],
    })
    response = client.get("/api/shifts/s1/available-agents")

    assert response.status_code == 200
    assert response.get_json() == [{"id": "a1", "name": "Libre"}]


def test_qualification_expiree_exclue_par_l_api(client_avec_donnees):
    client = client_avec_donnees({
        "agents": [
            {"id": "a1", "name": "Valide", "qualifications": [{"code": "GUARD_LICENSE", "expiresOn": "2030-01-01"}]},
            {"id": "a2", "name": "Expirée", "qualifications": [{"code": "GUARD_LICENSE", "expiresOn": "2026-09-01"}]},
        ],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": ["GUARD_LICENSE"], "headcount": 1}],
        "assignments": [],
    })
    assert client.get("/api/shifts/s1/available-agents").get_json() == [{"id": "a1", "name": "Valide"}]


@pytest.mark.parametrize("shift_id", ["shf_1", "shf_2"])
def test_marc_devient_indisponible_s_il_est_affecte_au_quart_qui_chevauche(client_avec_donnees, shift_id):
    # Même scénario, mais Marc est affecté à l'autre quart : il n'est plus libre
    data = json.loads(FIXTURE.read_text(encoding="utf-8"))
    autre = "shf_2" if shift_id == "shf_1" else "shf_1"
    data["assignments"].append({"id": "asg_x", "shiftId": autre, "agentId": "agt_3"})

    response = client_avec_donnees(data).get(f"/api/shifts/{shift_id}/available-agents")

    assert response.get_json() == []
