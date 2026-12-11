# API Flask servie par gunicorn. Le stockage est choisi par STORAGE (voir Storage/__init__.py).
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Dépendances d'abord : cette couche reste en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install -r requirements.txt gunicorn

COPY . .

# Utilisateur non-root ; /data reçoit data.json (STORAGE=json) ou evolve.db (STORAGE=sqlite)
RUN useradd --create-home --uid 10001 app \
    && mkdir -p /data \
    && chown app:app /data
USER app

ENV STORAGE=json \
    DATA_FILE=/data/data.json \
    SQLITE_PATH=/data/evolve.db \
    SEED_FILE=/app/data.seed.json \
    SEED_MODE=if-empty

EXPOSE 5000

HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:5000/api/storage', timeout=2)"

# 1) initialise le stockage (attend que la base soit prête), 2) démarre l'API.
# Un seul worker (le verrou de réservation est en mémoire), plusieurs threads.
CMD ["sh", "-c", "python seed.py && exec gunicorn --bind 0.0.0.0:5000 --workers 1 --threads 8 --access-logfile - app:app"]
