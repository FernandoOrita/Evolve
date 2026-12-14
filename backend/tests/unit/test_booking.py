"""Tests UNITAIRES de la réservation : Schedule.book, sans Flask ni fichier."""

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
from tests.conftest import make_agent


def ids(agents) -> list[str]:
    return [a.id for a in agents]


# --- Succès -------------------------------------------------------------------------------

class TestReservationReussie:
    def test_marc_sur_shf_2_cree_asg_2(self, scenario: Schedule):
        assignment = scenario.book("shf_2", "agt_3")

        assert assignment == Assignment("asg_2", "shf_2", "agt_3")
        assert assignment in scenario.assignments

    def test_marc_n_est_plus_disponible_pour_ce_quart(self, scenario: Schedule):
        scenario.book("shf_2", "agt_3")
        assert scenario.available_agents("shf_2") == []

    def test_marc_n_est_plus_disponible_pour_le_quart_qui_chevauche(self, scenario: Schedule):
        scenario.book("shf_2", "agt_3")
        assert "agt_3" not in ids(scenario.available_agents("shf_1"))


# --- Refus : rien ne change ----------------------------------------------------------------

class TestReservationRefusee:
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
    def test_refus_ne_modifie_pas_les_affectations(self, scenario: Schedule, shift_id, agent_id, erreur):
        avant = list(scenario.assignments)

        with pytest.raises(erreur):
            scenario.book(shift_id, agent_id)

        assert scenario.assignments == avant

    def test_double_reservation_sur_un_quart_qui_chevauche(self, scenario: Schedule):
        scenario.book("shf_1", "agt_3")
        avant = list(scenario.assignments)

        with pytest.raises(AgentUnavailableError, match="chevauche"):
            scenario.book("shf_2", "agt_3")
        assert scenario.assignments == avant

    def test_le_message_explique_la_qualification_manquante(self, scenario: Schedule):
        with pytest.raises(AgentUnavailableError, match="CROWD_CONTROL"):
            scenario.book("shf_2", "agt_1")


# --- Quart complet ------------------------------------------------------------------------

class TestQuartComplet:
    @pytest.fixture
    def complet(self, scenario: Schedule) -> Schedule:
        """shf_2 (headcount 1) occupé par Marc + un agent qualifié et libre qui voudrait y aller."""
        scenario.book("shf_2", "agt_3")
        scenario.agents.append(
            make_agent("agt_4", "Léa Gagnon", {"GUARD_LICENSE": date(2030, 1, 1), "CROWD_CONTROL": date(2030, 1, 1)})
        )
        return scenario

    def test_quart_complet_leve_shift_full(self, complet: Schedule):
        avant = list(complet.assignments)

        with pytest.raises(ShiftFullError):
            complet.book("shf_2", "agt_4")
        assert complet.assignments == avant

    def test_complet_est_verifie_avant_la_disponibilite(self, complet: Schedule):
        # Jordan n'est pas qualifié, mais le quart étant plein, la réponse est 409 et non 422
        with pytest.raises(ShiftFullError):
            complet.book("shf_2", "agt_1")


# --- Numérotation des affectations --------------------------------------------------------

@pytest.mark.parametrize(
    ("existants", "attendu"),
    [
        ([], "asg_1"),
        (["asg_1"], "asg_2"),
        (["asg_3", "asg_10", "asg_2"], "asg_11"),   # numérique, pas alphabétique
        (["asg_1", "autre-format"], "asg_2"),       # les ids d'un autre format sont ignorés
    ],
)
def test_next_assignment_id(existants, attendu):
    schedule = Schedule(assignments=[Assignment(i, "s", "a") for i in existants])
    assert schedule.next_assignment_id() == attendu
