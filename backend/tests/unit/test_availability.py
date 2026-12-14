"""Tests UNITAIRES : la règle de disponibilité, testée directement sur les modèles.

Pas de Flask, pas de fichier JSON : on construit les objets en Python.
Chaque test vérifie UNE règle, avec des données minimales, pour qu'un échec pointe la cause exacte.
"""

from __future__ import annotations

from datetime import date, timedelta

import pytest

from models import Assignment, Schedule, Shift
from tests.conftest import make_agent, utc


def ids(agents) -> list[str]:
    return [a.id for a in agents]


# --- Le scénario de l'énoncé --------------------------------------------------------------

class TestScenarioEnonce:
    def test_shf_2_seul_marc_a_les_deux_qualifications(self, scenario: Schedule):
        assert ids(scenario.available_agents("shf_2")) == ["agt_3"]

    def test_shf_1_seul_marc_apres_exclusion_de_priya_et_jordan(self, scenario: Schedule):
        assert ids(scenario.available_agents("shf_1")) == ["agt_3"]

    def test_priya_exclue_car_licence_expiree(self, scenario: Schedule):
        assert not scenario.is_agent_available(scenario.get_agent("agt_2"), scenario.get_shift("shf_1"))

    def test_jordan_exclu_de_shf_1_car_deja_affecte(self, scenario: Schedule):
        assert not scenario.is_agent_available(scenario.get_agent("agt_1"), scenario.get_shift("shf_1"))

    def test_quart_inconnu_leve_keyerror(self, scenario: Schedule):
        with pytest.raises(KeyError):
            scenario.available_agents("shf_inconnu")


# --- Règle 1 : qualifications -------------------------------------------------------------

SHIFT = Shift("s1", "Site", utc(2026, 9, 15, 22), utc(2026, 9, 16, 6), ["GUARD_LICENSE"], 1)


class TestQualifications:
    def test_qualification_manquante(self):
        agent = make_agent("a", "A", {"FIRST_AID": date(2030, 1, 1)})
        assert not Schedule([agent], [SHIFT], []).is_agent_available(agent, SHIFT)

    def test_qualification_expiree_avant_le_quart(self):
        agent = make_agent("a", "A", {"GUARD_LICENSE": date(2026, 9, 1)})
        assert not Schedule([agent], [SHIFT], []).is_agent_available(agent, SHIFT)

    def test_expire_le_jour_du_debut_reste_valide(self):
        # Énoncé : « expiresOn on or after the shift's start ». Le quart commence le 15 sept. à 22 h :
        # une qualification qui expire le 15 est valide, même si le quart de nuit finit le 16.
        agent = make_agent("a", "A", {"GUARD_LICENSE": date(2026, 9, 15)})
        assert Schedule([agent], [SHIFT], []).is_agent_available(agent, SHIFT)

    def test_expire_la_veille_du_debut_est_refusee(self):
        agent = make_agent("a", "A", {"GUARD_LICENSE": date(2026, 9, 14)})
        assert not Schedule([agent], [SHIFT], []).is_agent_available(agent, SHIFT)

    def test_toutes_les_qualifications_sont_exigees(self):
        shift = Shift("s2", "Site", utc(2026, 9, 15, 22), utc(2026, 9, 16, 6), ["GUARD_LICENSE", "CROWD_CONTROL"], 1)
        partiel = make_agent("a", "A", {"GUARD_LICENSE": date(2030, 1, 1)})
        complet = make_agent("b", "B", {"GUARD_LICENSE": date(2030, 1, 1), "CROWD_CONTROL": date(2030, 1, 1)})
        assert ids(Schedule([partiel, complet], [shift], []).available_agents("s2")) == ["b"]


# --- Règles 2 et 3 : affectations ---------------------------------------------------------

class TestAffectations:
    @pytest.fixture
    def agent(self):
        return make_agent("a", "A", {"GUARD_LICENSE": date(2030, 1, 1)})

    def test_deja_affecte_a_ce_quart(self, agent):
        schedule = Schedule([agent], [SHIFT], [Assignment("x", SHIFT.id, agent.id)])
        assert not schedule.is_agent_available(agent, SHIFT)

    def test_affecte_a_un_quart_qui_chevauche(self, agent):
        autre = Shift("s9", "Ailleurs", utc(2026, 9, 16, 4), utc(2026, 9, 16, 8), [], 1)
        schedule = Schedule([agent], [SHIFT, autre], [Assignment("x", autre.id, agent.id)])
        assert not schedule.is_agent_available(agent, SHIFT)

    def test_quart_qui_commence_a_la_fin_ne_chevauche_pas(self, agent):
        # Cas limite : l'autre quart commence exactement à 6 h, quand SHIFT finit
        suivant = Shift("s9", "Ailleurs", utc(2026, 9, 16, 6), utc(2026, 9, 16, 14), [], 1)
        schedule = Schedule([agent], [SHIFT, suivant], [Assignment("x", suivant.id, agent.id)])
        assert schedule.is_agent_available(agent, SHIFT)

    def test_affecte_a_un_autre_jour_reste_disponible(self, agent):
        autre_jour = Shift("s9", "Ailleurs", utc(2026, 9, 20, 22), utc(2026, 9, 21, 6), [], 1)
        schedule = Schedule([agent], [SHIFT, autre_jour], [Assignment("x", autre_jour.id, agent.id)])
        assert schedule.is_agent_available(agent, SHIFT)


# --- Quart sans qualification exigée ------------------------------------------------------

SANS_QUALIF = Shift("s0", "Site", utc(2026, 9, 15, 22), utc(2026, 9, 16, 6), [], 1)


class TestQuartSansQualification:
    def test_tout_le_monde_passe_le_controle_des_qualifications(self):
        sans = make_agent("a", "Aucune qualif", {})
        expiree = make_agent("b", "Qualif expirée", {"GUARD_LICENSE": date(2020, 1, 1)})
        schedule = Schedule([sans, expiree], [SANS_QUALIF], [])
        assert ids(schedule.available_agents("s0")) == ["a", "b"]

    def test_la_double_reservation_s_applique_quand_meme(self):
        agent = make_agent("a", "A", {})
        autre = Shift("s9", "Ailleurs", utc(2026, 9, 16, 5), utc(2026, 9, 16, 9), [], 1)
        schedule = Schedule([agent], [SANS_QUALIF, autre], [Assignment("x", autre.id, agent.id)])
        assert schedule.available_agents("s0") == []

    def test_deja_affecte_a_ce_quart_reste_exclu(self):
        agent = make_agent("a", "A", {})
        schedule = Schedule([agent], [SANS_QUALIF], [Assignment("x", SANS_QUALIF.id, agent.id)])
        assert schedule.available_agents("s0") == []


# --- Quarts de nuit -----------------------------------------------------------------------

class TestQuartDeNuit:
    def test_22h_a_6h_dure_8_heures(self):
        nuit = Shift.from_dict({"id": "n", "site": "X", "start": "2026-09-15T22:00:00Z",
                                "end": "2026-09-16T06:00:00Z"})
        assert nuit.duration == timedelta(hours=8)

    def test_chevauche_un_quart_du_matin_le_lendemain(self):
        matin = Shift("m", "X", utc(2026, 9, 16, 5), utc(2026, 9, 16, 13), [], 1)
        assert SHIFT.overlaps(matin) and matin.overlaps(SHIFT)

    def test_ne_chevauche_pas_le_quart_de_jour_de_la_veille(self):
        jour = Shift("j", "X", utc(2026, 9, 15, 14), utc(2026, 9, 15, 22), [], 1)
        assert not SHIFT.overlaps(jour) and not jour.overlaps(SHIFT)

    def test_fin_avant_le_debut_est_refusee(self):
        with pytest.raises(ValueError):
            Shift("x", "X", utc(2026, 9, 15, 22), utc(2026, 9, 15, 6), [], 1)


# --- Format de sortie ---------------------------------------------------------------------

def test_dto_sans_qualifications(scenario: Schedule):
    assert scenario.get_agent("agt_3").to_available_agent_dto() == {"id": "agt_3", "name": "Marc Tremblay"}
