"""Tests UNITAIRES de JsonData.save / JsonData.load, sur un fichier temporaire."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest

from models import Assignment, Schedule
from database.json_file import JsonData

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "data.json"


@pytest.fixture
def data_file(tmp_path, monkeypatch) -> Path:
    fichier = tmp_path / "data.json"
    shutil.copy(FIXTURE, fichier)
    monkeypatch.setenv("DATA_FILE", str(fichier))
    return fichier


def test_save_puis_load_redonne_les_memes_donnees(data_file):
    schedule = JsonData.load()
    schedule.assignments.append(Assignment("asg_2", "shf_2", "agt_3"))

    JsonData.save(schedule)

    assert JsonData.load() == schedule


def test_le_fichier_garde_le_format_d_origine(data_file):
    JsonData.save(JsonData.load())

    sauvegarde = json.loads(data_file.read_text(encoding="utf-8"))
    original = json.loads(FIXTURE.read_text(encoding="utf-8"))
    assert sauvegarde == original   # camelCase, dates ISO avec « Z », qualifications imbriquées


def test_aucun_fichier_temporaire_ne_reste(data_file):
    JsonData.save(JsonData.load())
    assert [p.name for p in data_file.parent.iterdir()] == ["data.json"]


def test_save_ecrit_les_accents_lisiblement(data_file):
    schedule = JsonData.load()
    schedule.agents[0].name = "Éloïse Bédard"

    JsonData.save(schedule)

    assert "Éloïse Bédard" in data_file.read_text(encoding="utf-8")


def test_echec_d_ecriture_laisse_le_fichier_intact(data_file, monkeypatch):
    avant = data_file.read_bytes()

    def explose(*args, **kwargs):
        raise OSError("disque plein")

    monkeypatch.setattr("database.json_file.json.dump", explose)
    with pytest.raises(OSError):
        JsonData.save(Schedule())

    assert data_file.read_bytes() == avant
    assert [p.name for p in data_file.parent.iterdir()] == ["data.json"]
