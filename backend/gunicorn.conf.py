"""Configuration gunicorn (chargée par : gunicorn -c gunicorn.conf.py app:app).

Nombre de workers selon le stockage :
- PostgreSQL : l'atomicité est garantie par la base (verrous de ligne, contraintes), donc
  plusieurs processus peuvent écrire en même temps -> 2 x CPU + 1 workers (max 8).
- Les autres stockages : le verrou est dans le processus -> 1 seul worker (plusieurs threads).
WEB_CONCURRENCY et GUNICORN_THREADS permettent de forcer les valeurs.
"""

import multiprocessing
import os

from database import storage_kind

MULTI_WRITER_STORAGES = {"postgres"}

bind = f"0.0.0.0:{os.getenv('PORT', '5000')}"
threads = int(os.getenv("GUNICORN_THREADS", "8"))
default_workers = min(2 * multiprocessing.cpu_count() + 1, 8) if storage_kind() in MULTI_WRITER_STORAGES else 1
workers = int(os.getenv("WEB_CONCURRENCY", str(default_workers)))
accesslog = "-"
timeout = 30
