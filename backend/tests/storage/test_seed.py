"""Initialisation par seed.py : les trois modes, sur le stockage JSON et SQLite."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from Models import Assignment
from seed import seed
from tests.storage.conftest import same

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"


def test_if_empty_initialise_un_stockage_vide(local_storage, seed_schedule):
    message = seed(local_storage, FIXTURE, "if-empty")

    assert "3 agents, 2 quarts, 1 affectations" in message
    assert same(local_storage.load()) == same(seed_schedule)


def test_if_empty_ne_touche_pas_aux_donnees_existantes(local_storage, seed_schedule):
    local_storage.replace_all(seed_schedule)
    local_storage.add_assignment(Assignment("asg_2", "shf_2", "agt_3"))

    message = seed(local_storage, FIXTURE, "if-empty")

    assert "rien à faire" in message
    assert len(local_storage.load().assignments) == 2


def test_always_remet_les_donnees_d_origine(local_storage, seed_schedule):
    local_storage.replace_all(seed_schedule)
    local_storage.add_assignment(Assignment("asg_2", "shf_2", "agt_3"))

    seed(local_storage, FIXTURE, "always")

    assert same(local_storage.load()) == same(seed_schedule)


def test_never_et_sans_fichier_ne_font_rien(local_storage):
    assert seed(local_storage, FIXTURE, "never") == "initialisation désactivée"
    assert seed(local_storage, None, "if-empty") == "initialisation désactivée"
    assert local_storage.is_empty()


def test_un_json_au_choix(local_storage, tmp_path):
    autre = tmp_path / "autre.json"
    autre.write_text(json.dumps({
        "agents": [{"id": "a1", "name": "Zoé", "qualifications": []}],
        "shifts": [], "assignments": [],
    }), encoding="utf-8")

    seed(local_storage, autre, "always")

    assert [a.name for a in local_storage.load().agents] == ["Zoé"]


def test_fichier_introuvable_ou_mode_invalide(local_storage, tmp_path):
    with pytest.raises(FileNotFoundError):
        seed(local_storage, tmp_path / "absent.json", "always")
    with pytest.raises(ValueError):
        seed(local_storage, FIXTURE, "parfois")
