"""Le CONTRAT de stockage : chaque implémentation doit se comporter pareil.

Chaque test tourne une fois par stockage (json, sqlite, et les bases définies par TEST_*).
"""

from __future__ import annotations

import pytest

from Models import Assignment, Schedule, ShiftFullError
from tests.storage.conftest import same


def test_un_stockage_neuf_est_vide(storage):
    assert storage.is_empty()


def test_replace_all_puis_load_redonne_les_memes_donnees(storage, seed_schedule):
    storage.replace_all(seed_schedule)

    assert same(storage.load()) == same(seed_schedule)
    assert not storage.is_empty()


def test_les_dates_gardent_le_fuseau_utc(storage, seed_schedule):
    storage.replace_all(seed_schedule)
    shift = storage.load().get_shift("shf_1")

    assert shift.start.isoformat() == "2026-09-15T22:00:00+00:00"
    assert shift.duration.total_seconds() == 8 * 3600


def test_add_assignment_est_visible_au_prochain_load(storage, seed_schedule):
    storage.replace_all(seed_schedule)

    storage.add_assignment(Assignment("asg_2", "shf_2", "agt_3"))

    assert storage.load().assignments == [
        Assignment("asg_1", "shf_1", "agt_1"),
        Assignment("asg_2", "shf_2", "agt_3"),
    ]


def test_replace_all_efface_les_anciennes_donnees(storage, seed_schedule):
    storage.replace_all(seed_schedule)
    storage.add_assignment(Assignment("asg_2", "shf_2", "agt_3"))

    storage.replace_all(seed_schedule)

    assert same(storage.load()) == same(seed_schedule)


def test_replace_all_avec_un_planning_vide(storage, seed_schedule):
    storage.replace_all(seed_schedule)
    storage.replace_all(Schedule())

    assert storage.is_empty()
    assert storage.load() == Schedule()


def test_scenario_complet_reservation_puis_disponibilites(storage, seed_schedule):
    """Le parcours de l'API, sans Flask : charger, réserver, enregistrer, recharger."""
    storage.replace_all(seed_schedule)

    schedule = storage.load()
    storage.add_assignment(schedule.book("shf_2", "agt_3"))

    reloaded = storage.load()
    assert reloaded.available_agents("shf_2") == []
    assert reloaded.available_agents("shf_1") == []   # Marc chevauche maintenant shf_1
    with pytest.raises(ShiftFullError):
        reloaded.book("shf_2", "agt_3")


def test_describe_ne_contient_pas_de_mot_de_passe(storage):
    info = storage.describe()

    assert set(info) == {"type", "label", "location"}
    assert "password" not in info["location"].lower()
    assert ":evolve@" not in info["location"]
