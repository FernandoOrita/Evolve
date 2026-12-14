"""Le CONTRAT de stockage : chaque implémentation doit se comporter pareil.

Chaque test tourne une fois par stockage (json, et postgres si TEST_POSTGRES_URL est défini).
Ce sont les méthodes qu'utilise l'API : get_shift, available_agents (paginé), book (atomique).
"""

from __future__ import annotations

from datetime import date

import pytest

from models import (
    AgentNotFoundError,
    AgentUnavailableError,
    Assignment,
    Schedule,
    ShiftFullError,
    ShiftNotFoundError,
)
from models import AgentRef
from tests.conftest import make_agent
from tests.storage.conftest import same

MARC = AgentRef("agt_3", "Marc Tremblay")


@pytest.fixture
def seeded(storage, seed_schedule):
    storage.replace_all(seed_schedule)
    return storage


# --- Initialisation et export ---------------------------------------------------------------

def test_un_stockage_neuf_est_vide(storage):
    assert storage.is_empty()


def test_replace_all_puis_load_redonne_les_memes_donnees(seeded, seed_schedule):
    assert same(seeded.load()) == same(seed_schedule)
    assert not seeded.is_empty()


def test_replace_all_efface_les_anciennes_donnees(seeded, seed_schedule):
    seeded.book("shf_2", "agt_3")
    seeded.replace_all(seed_schedule)

    assert same(seeded.load()) == same(seed_schedule)


def test_replace_all_avec_un_planning_vide(seeded):
    seeded.replace_all(Schedule())

    assert seeded.is_empty()
    assert seeded.load() == Schedule()


# --- get_shift ------------------------------------------------------------------------------

def test_get_shift(seeded):
    shift = seeded.get_shift("shf_2")

    assert shift.required_qualifications == ["GUARD_LICENSE", "CROWD_CONTROL"]   # ordre conservé
    assert shift.start.isoformat() == "2026-09-15T23:00:00+00:00"                # fuseau UTC conservé
    assert shift.headcount == 1


def test_get_shift_inconnu(seeded):
    assert seeded.get_shift("shf_inconnu") is None


# --- available_agents ------------------------------------------------------------------------

def test_disponibles_scenario_de_l_enonce(seeded):
    for shift_id in ("shf_1", "shf_2"):
        page = seeded.available_agents(seeded.get_shift(shift_id), limit=100)
        assert page.items == [MARC]
        assert page.next_cursor is None


def test_expiration_comparee_au_debut_du_quart(storage, seed_schedule):
    # shf_1 : 15 sept. 22 h -> 16 sept. 6 h. Énoncé : « expiresOn on or after the shift's start ».
    jour_du_debut = make_agent("agt_8", "Expire le jour du début", {"GUARD_LICENSE": date(2026, 9, 15)})
    la_veille = make_agent("agt_9", "Expire la veille", {"GUARD_LICENSE": date(2026, 9, 14)})
    storage.replace_all(Schedule(seed_schedule.agents + [jour_du_debut, la_veille],
                                 seed_schedule.shifts, seed_schedule.assignments))

    ids = [a.id for a in storage.available_agents(storage.get_shift("shf_1"), 100).items]
    assert "agt_8" in ids and "agt_9" not in ids

    with pytest.raises(AgentUnavailableError):    # avant de remplir la dernière place de shf_1
        storage.book("shf_1", "agt_9")
    assert storage.book("shf_1", "agt_8").agent_id == "agt_8"


def test_pagination_par_curseur(seeded):
    """Quart sans qualification exigée : les 2 agents libres (agt_2, agt_3), une page à la fois."""
    seeded.replace_all(Schedule.from_dict({
        "agents": [{"id": f"agt_{i}", "name": f"Agent {i}", "qualifications": []} for i in (1, 2, 3)],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": [], "headcount": 3}],
        "assignments": [{"id": "asg_1", "shiftId": "s1", "agentId": "agt_1"}],
    }))
    shift = seeded.get_shift("s1")

    first = seeded.available_agents(shift, limit=1)
    second = seeded.available_agents(shift, limit=1, after=first.next_cursor)

    assert [a.id for a in first.items] == ["agt_2"] and first.next_cursor == "agt_2"
    assert [a.id for a in second.items] == ["agt_3"] and second.next_cursor is None


# --- book -------------------------------------------------------------------------------------

def test_book_marc_sur_shf_2(seeded):
    assignment = seeded.book("shf_2", "agt_3")

    assert assignment == Assignment("asg_2", "shf_2", "agt_3")
    assert assignment in seeded.load().assignments


def test_book_est_visible_tout_de_suite_par_available_agents(seeded):
    seeded.book("shf_2", "agt_3")

    assert seeded.available_agents(seeded.get_shift("shf_2"), limit=100).items == []
    assert seeded.available_agents(seeded.get_shift("shf_1"), limit=100).items == []   # chevauchement


@pytest.mark.parametrize(
    ("shift_id", "agent_id", "erreur"),
    [
        ("shf_inconnu", "agt_3", ShiftNotFoundError),
        ("shf_2", "agt_inconnu", AgentNotFoundError),
        ("shf_2", "agt_1", AgentUnavailableError),   # Jordan : pas de CROWD_CONTROL
        ("shf_1", "agt_2", AgentUnavailableError),   # Priya : licence expirée
        ("shf_1", "agt_1", AgentUnavailableError),   # Jordan : déjà affecté à shf_1
    ],
)
def test_book_refuse_sans_rien_ecrire(seeded, seed_schedule, shift_id, agent_id, erreur):
    with pytest.raises(erreur):
        seeded.book(shift_id, agent_id)

    assert same(seeded.load()) == same(seed_schedule)


def test_book_double_reservation_qui_chevauche(seeded):
    seeded.book("shf_1", "agt_3")

    with pytest.raises(AgentUnavailableError, match="chevauche"):
        seeded.book("shf_2", "agt_3")


def test_book_quart_complet(seeded, seed_schedule):
    seed_schedule.agents.append(
        make_agent("agt_4", "Léa Gagnon", {"GUARD_LICENSE": date(2030, 1, 1), "CROWD_CONTROL": date(2030, 1, 1)})
    )
    seeded.replace_all(seed_schedule)
    seeded.book("shf_2", "agt_3")   # 1/1

    with pytest.raises(ShiftFullError):
        seeded.book("shf_2", "agt_4")
    assert len(seeded.load().assignments) == 2


def test_les_ids_continuent_apres_ceux_du_fichier(seeded, seed_schedule):
    seed_schedule.agents.append(make_agent("agt_4", "Léa", {"GUARD_LICENSE": date(2030, 1, 1)}))
    seeded.replace_all(seed_schedule)

    first = seeded.book("shf_2", "agt_3")
    second = seeded.book("shf_1", "agt_4")

    assert (first.id, second.id) == ("asg_2", "asg_3")


# --- describe ---------------------------------------------------------------------------------

def test_describe_ne_contient_pas_de_mot_de_passe(storage):
    info = storage.describe()

    assert set(info) == {"type", "label", "tenant", "location", "atomicity"}
    assert "password" not in info["location"].lower()
    assert ":evolve@" not in info["location"]
