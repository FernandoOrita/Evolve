"""Initialise le stockage choisi (STORAGE) à partir d'un fichier JSON.

    SEED_FILE   fichier JSON au format de data.json (vide = pas d'initialisation)
    SEED_MODE   if-empty (défaut) : seulement si le stockage est vide
                always            : remplace tout à chaque démarrage (repart de zéro)
                never             : n'initialise jamais

Usage :
    python seed.py                                  # selon les variables d'environnement
    python seed.py --file data.seed.json --mode always

Lancé par le conteneur après les migrations (python -m database.migrate) et avant l'API.
Attend que la base réponde (elle peut démarrer plus lentement).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

from database.migrate import SchemaNotReadyError
from models import Schedule
from repositories import ScheduleRepository, create_repository

MODES = ("if-empty", "always", "never")
PROJECT_ROOT = Path(__file__).resolve().parent


def read_seed(path: Path) -> Schedule:
    with path.open(encoding="utf-8") as f:
        return Schedule.from_dict(json.load(f))   # valide le contenu (dates, quarts, parent/enfant)


def seed(storage: ScheduleRepository, seed_file: Path | None, mode: str) -> str:
    """Applique la règle d'initialisation et retourne ce qui a été fait (pour le journal)."""
    if mode not in MODES:
        raise ValueError(f"SEED_MODE={mode!r} invalide : {', '.join(MODES)}")
    if mode == "never" or seed_file is None:
        return "initialisation désactivée"
    if not seed_file.is_file():
        raise FileNotFoundError(f"SEED_FILE introuvable : {seed_file}")
    if mode == "if-empty" and not storage.is_empty():
        return "données déjà présentes : rien à faire"

    schedule = read_seed(seed_file)
    storage.replace_all(schedule)
    return (
        f"{len(schedule.agents)} agents, {len(schedule.shifts)} quarts, "
        f"{len(schedule.assignments)} affectations importés depuis {seed_file}"
    )


def connect_with_retry(attempts: int = 30, delay: float = 2.0) -> ScheduleRepository:
    """La base peut ne pas être prête au démarrage du conteneur : on réessaie."""
    for attempt in range(1, attempts + 1):
        try:
            storage = create_repository()
            storage.is_empty()   # vraie requête : la connexion fonctionne
            return storage
        except (ValueError, SchemaNotReadyError):
            raise   # mauvaise configuration ou migrations non appliquées : inutile de réessayer
        except Exception as e:  # noqa: BLE001 - pilote indisponible, base pas prête…
            if attempt == attempts:
                raise
            print(f"[seed] stockage pas prêt ({type(e).__name__}), nouvel essai {attempt}/{attempts}…", flush=True)
            time.sleep(delay)
    raise RuntimeError("inaccessible")


def main(argv: list[str] | None = None) -> int:
    load_dotenv(PROJECT_ROOT / ".env")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--file", default=os.getenv("SEED_FILE") or None, help="fichier JSON (défaut : SEED_FILE)")
    parser.add_argument("--mode", default=os.getenv("SEED_MODE", "if-empty"), choices=MODES)
    args = parser.parse_args(argv)

    seed_file = Path(args.file) if args.file else None
    if seed_file and not seed_file.is_absolute():
        seed_file = PROJECT_ROOT / seed_file

    storage = connect_with_retry()
    print(f"[seed] stockage : {storage.label} ({storage.location()})", flush=True)
    print(f"[seed] {seed(storage, seed_file, args.mode)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
