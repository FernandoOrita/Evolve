"""ATOMICITÉ des réservations : deux requêtes qui visent la dernière place ne réussissent pas toutes les deux.

- PostgreSQL : de vrais threads qui réservent EN MÊME TEMPS (barrière), chacun avec sa connexion.
- Stockages « tout en mémoire » : le verrou est pris sans attendre ; si une réservation écrit
  déjà, la suivante échoue tout de suite (BookingConflictError).
"""

from __future__ import annotations

import threading
from concurrent.futures import ThreadPoolExecutor

import pytest

from Models import BookingConflictError, Schedule, ShiftFullError
from tests.storage.conftest import make_storage


def schedule_with_free_agents(n_agents: int, headcount: int) -> Schedule:
    return Schedule.from_dict({
        "agents": [{"id": f"agt_{i:03d}", "name": f"Agent {i}", "qualifications": []} for i in range(n_agents)],
        "shifts": [{"id": "s1", "site": "X", "start": "2026-09-15T22:00:00Z", "end": "2026-09-16T06:00:00Z",
                    "requiredQualifications": [], "headcount": headcount}],
        "assignments": [],
    })


def book_all_at_once(storage, agent_ids: list[str]) -> list[str]:
    """Lance une réservation par agent, toutes libérées au même instant. Retourne le résultat de chacune."""
    barrier = threading.Barrier(len(agent_ids))

    def attempt(agent_id: str) -> str:
        barrier.wait()   # tout le monde part ensemble
        try:
            storage.book("s1", agent_id)
            return "201"
        except (BookingConflictError, ShiftFullError) as e:
            return type(e).__name__

    with ThreadPoolExecutor(max_workers=len(agent_ids)) as pool:
        return list(pool.map(attempt, agent_ids))


# --- PostgreSQL : vraie concurrence -----------------------------------------------------------

@pytest.fixture
def postgres(tmp_path, monkeypatch):
    """PostgreSQL seulement (TEST_POSTGRES_URL) : la concurrence réelle entre connexions."""
    value, cleanup = make_storage("postgres", tmp_path, monkeypatch)
    yield value
    cleanup()


def text(sql: str):
    from sqlalchemy import text as sql_text   # importé ici : sqlalchemy est inutile pour les tests JSON
    return sql_text(sql)


@pytest.mark.db
@pytest.mark.parametrize("headcount", [1, 3])
def test_vingt_requetes_simultanees_ne_depassent_jamais_les_places(postgres, headcount):
    postgres.replace_all(schedule_with_free_agents(20, headcount))

    results = book_all_at_once(postgres, [f"agt_{i:03d}" for i in range(20)])

    assert results.count("201") <= headcount
    assert results.count("201") >= 1                                  # au moins une passe
    assert set(results) - {"201"} <= {"BookingConflictError", "ShiftFullError"}
    with postgres.engine.connect() as conn:
        saved = conn.execute(text("SELECT count(*) FROM assignments WHERE shift_id = 's1'")).scalar_one()
        counter = conn.execute(text("SELECT assigned_count FROM shifts WHERE id = 's1'")).scalar_one()
    assert saved == counter == results.count("201")


@pytest.mark.db
def test_un_verrou_tenu_fait_echouer_immediatement_la_seconde(postgres):
    """Une transaction tient la ligne du quart : la réservation échoue tout de suite (NOWAIT)."""
    postgres.replace_all(schedule_with_free_agents(2, 1))

    with postgres.engine.begin() as other:
        other.execute(text("SELECT 1 FROM shifts WHERE id = 's1' FOR UPDATE"))
        with pytest.raises(BookingConflictError):
            postgres.book("s1", "agt_000")

    assert postgres.book("s1", "agt_000").shift_id == "s1"   # verrou relâché : ça passe


@pytest.mark.db
def test_la_contrainte_d_exclusion_refuse_un_chevauchement_ecrit_directement(postgres):
    """Filet de sécurité : même en SQL brut, un agent ne peut pas avoir deux quarts qui se chevauchent."""
    postgres.replace_all(schedule_with_free_agents(1, 1))
    postgres.book("s1", "agt_000")

    with pytest.raises(Exception, match="assignments_no_overlap"):
        with postgres.engine.begin() as conn:
            conn.execute(text("""
                INSERT INTO shifts (id, site, start_at, end_at, headcount)
                VALUES ('s2', 'Y', '2026-09-16T05:00:00Z', '2026-09-16T09:00:00Z', 1);
                INSERT INTO assignments (shift_id, agent_id, period)
                VALUES ('s2', 'agt_000', tstzrange('2026-09-16T05:00:00Z', '2026-09-16T09:00:00Z'));
            """))


@pytest.mark.db
def test_le_check_refuse_le_surbooking_ecrit_directement(postgres):
    postgres.replace_all(schedule_with_free_agents(1, 1))
    postgres.book("s1", "agt_000")

    with pytest.raises(Exception, match="shifts_not_overbooked"):
        with postgres.engine.begin() as conn:
            conn.execute(text("UPDATE shifts SET assigned_count = 2 WHERE id = 's1'"))


# --- Stockages « tout en mémoire » : verrou du processus --------------------------------------

def test_verrou_du_processus_fait_echouer_la_seconde_immediatement(local_storage):
    local_storage.replace_all(schedule_with_free_agents(2, 2))

    with local_storage._write_lock:   # simule une réservation en cours d'écriture
        with pytest.raises(BookingConflictError):
            local_storage.book("s1", "agt_000")

    assert local_storage.book("s1", "agt_000").shift_id == "s1"


def test_stockage_local_derniere_place_une_seule_reussit(local_storage):
    local_storage.replace_all(schedule_with_free_agents(10, 1))

    results = book_all_at_once(local_storage, [f"agt_{i:03d}" for i in range(10)])

    assert results.count("201") == 1
    assert len(local_storage.load().assignments) == 1
