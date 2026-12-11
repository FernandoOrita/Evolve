"""Lecture du fichier de données JSON défini dans .env (DATA_FILE, par défaut data.json)."""

from __future__ import annotations

# Ce fichier s'appelle json.py, mais « import json » charge bien le module standard :
# depuis Python 3, les imports sont absolus (Utils/json.py n'est accessible que par « Utils.json »).
import json
import os
import tempfile
from pathlib import Path

from dotenv import load_dotenv

from Models import Schedule

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_DATA_FILE = "data.json"

# Charge .env (à la racine du projet) dans os.environ. Une variable déjà définie dans
# l'environnement (ex. en production) a priorité sur le fichier.
load_dotenv(PROJECT_ROOT / ".env")


class JsonData:
    """Classe « statique » : uniquement des méthodes de classe, on ne l'instancie pas.

    Usage :
        from Utils.json import JsonData
        schedule = JsonData.load()
        schedule.agents, schedule.shifts, schedule.assignments
        JsonData.save(schedule)
    """

    def __init__(self) -> None:
        raise TypeError("JsonData est une classe statique : utiliser JsonData.load()")

    @staticmethod
    def data_path() -> Path:
        """Chemin du fichier JSON. Un chemin relatif est résolu depuis la racine du projet,
        pas depuis le dossier d'où on lance Python."""
        path = Path(os.getenv("DATA_FILE", DEFAULT_DATA_FILE))
        return path if path.is_absolute() else PROJECT_ROOT / path

    @classmethod
    def load(cls) -> Schedule:
        """Lit le JSON et retourne un Schedule (schedule.agents, .shifts, .assignments)."""
        path = cls.data_path()
        if not path.is_file():
            raise FileNotFoundError(f"Fichier de données introuvable : {path} (variable DATA_FILE dans .env)")
        try:
            with path.open(encoding="utf-8") as f:
                data = json.load(f)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON invalide dans {path} (ligne {e.lineno}, colonne {e.colno}) : {e.msg}") from e
        return Schedule.from_dict(data)

    @classmethod
    def save(cls, schedule: Schedule) -> None:
        """Réécrit le fichier JSON avec le contenu du Schedule.

        Écriture atomique : on écrit un fichier temporaire dans le même dossier, puis on le
        renomme par-dessus l'original (os.replace). En cas de plantage au milieu, data.json
        reste intact au lieu d'être à moitié écrit.
        """
        path = cls.data_path()
        fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=path.parent)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                json.dump(schedule.to_dict(), f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(tmp_name, path)
        except BaseException:
            Path(tmp_name).unlink(missing_ok=True)
            raise
