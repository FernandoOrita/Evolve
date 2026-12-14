"""Génère le volume de production dans une base PostgreSQL séparée, puis mesure les deux opérations.

Usage (depuis backend/) :
    python tools/perf_pg.py postgresql+psycopg://evolve:evolve@localhost:5433/evolve           # génère puis mesure (~5 min)
    python tools/perf_pg.py postgresql+psycopg://evolve:evolve@localhost:5433/evolve --reuse   # mesure seulement

L'URL donnée sert à créer la base evolve_perf (supprimée et recréée sans --reuse) ; elle n'est pas modifiée.
Mesure la couche stockage (ce que coûte la base), sans HTTP ni Flask.
"""
import random
import statistics
import sys
import time

from sqlalchemy import create_engine, text

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))   # backend/
from database.migrate import upgrade  # noqa: E402
from models import BookingError  # noqa: E402
from repositories import postgres_repository as ps  # noqa: E402
from repositories.postgres_repository import PostgresRepository  # noqa: E402

admin_url = sys.argv[1]
perf_url = admin_url.rsplit("/", 1)[0] + "/evolve_perf"

REUSE = "--reuse" in sys.argv
admin = create_engine(admin_url, isolation_level="AUTOCOMMIT")
if not REUSE:
    with admin.connect() as c:
        c.execute(text("DROP DATABASE IF EXISTS evolve_perf WITH (FORCE)"))
        c.execute(text("CREATE DATABASE evolve_perf"))

t0 = time.perf_counter()
upgrade(perf_url)                      # schéma et index : migrations Alembic
storage = PostgresRepository(perf_url)
with storage.engine.begin() as c:
    c.execute(text("ANALYZE"))
print(f"schéma / index : {time.perf_counter() - t0:.0f} s")
t0 = time.perf_counter()
with storage.engine.begin() as c:
  if not REUSE:
      c.execute(text("""
          INSERT INTO agents (id, name)
          SELECT 'agt_' || i, 'Agent ' || i FROM generate_series(1, 50000) i;

          INSERT INTO qualifications (agent_id, code, expires_on)
          SELECT 'agt_' || i, q.code, DATE '2026-01-01' + (random() * 1500)::int
          FROM generate_series(1, 50000) i
          CROSS JOIN (VALUES ('GUARD_LICENSE', 0.9), ('FIRST_AID', 0.5), ('CROWD_CONTROL', 0.3), ('FIREARM', 0.05)) q(code, p)
          WHERE random() < q.p;

          -- 500 000 quarts : 730 jours x 3 créneaux (6h, 14h, 22h) x 229 sites, 8 h chacun
          INSERT INTO shifts (id, site, start_at, end_at, headcount)
          SELECT 'shf_' || n, 'Site ' || site,
                 TIMESTAMPTZ '2026-01-01 00:00Z' + make_interval(days => d, hours => 6 + 8 * slot),
                 TIMESTAMPTZ '2026-01-01 00:00Z' + make_interval(days => d, hours => 14 + 8 * slot),
                 1 + (random() * 9)::int
          FROM (SELECT row_number() OVER () AS n, d, slot, site
                FROM generate_series(0, 729) d, generate_series(0, 2) slot, generate_series(1, 229) site) g
          WHERE n <= 500000;

          INSERT INTO shift_required_qualifications (shift_id, code, position)
          SELECT id, 'GUARD_LICENSE', 0 FROM shifts WHERE random() < 0.8;
          INSERT INTO shift_required_qualifications (shift_id, code, position)
          SELECT id, 'CROWD_CONTROL', 1 FROM shifts WHERE random() < 0.25;
      """))
      # ~3 M d'affectations : chaque agent travaille un jour sur 12 (jamais de chevauchement)
      c.execute(text("""
          CREATE TEMP TABLE shift_grid AS
          SELECT id, start_at, end_at,
                 (start_at::date - DATE '2026-01-01') AS d,
                 ((extract(hour FROM start_at AT TIME ZONE 'UTC')::int - 6) / 8) AS slot,
                 substring(site FROM 6)::int AS site
          FROM shifts;
          CREATE INDEX ON shift_grid (d, slot, site);

          INSERT INTO assignments (id, shift_id, agent_id, period)
          SELECT 'asg_' || row_number() OVER (), g.id, 'agt_' || a.i, tstzrange(g.start_at, g.end_at)
          FROM generate_series(1, 50000) a(i)
          CROSS JOIN generate_series(0, 729) day(d)
          JOIN shift_grid g ON g.d = day.d AND g.slot = a.i % 3 AND g.site = 1 + (a.i / 3) % 229
          WHERE (day.d + a.i) % 12 = 0;

          UPDATE shifts s SET headcount = GREATEST(s.headcount, c.n), assigned_count = c.n
          FROM (SELECT shift_id, count(*) n FROM assignments GROUP BY shift_id) c WHERE c.shift_id = s.id;
          SELECT setval('assignment_number_seq', (SELECT count(*) FROM assignments));
          ANALYZE;
      """))
print(f"génération : {time.perf_counter() - t0:.0f} s")

with storage.engine.connect() as c:
    for t in ("agents", "qualifications", "shifts", "assignments"):
        print(f"  {t:15} {c.execute(text(f'SELECT count(*) FROM {t}')).scalar_one():>10,}")


def bench(label, fn, n=200):
    times = []
    for _ in range(n):
        t = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t) * 1000)
    times.sort()
    print(f"{label:55} médiane {statistics.median(times):6.1f} ms   p95 {times[int(n * .95)]:6.1f} ms   max {times[-1]:6.1f} ms")


rnd = random.Random(1)
ids = [f"shf_{rnd.randint(1, 500000)}" for _ in range(2000)]
it = iter(ids)


def get_available(limit=100):
    shift = storage.get_shift(next(it))
    return storage.available_agents(shift, limit=limit)


print()
bench("GET available-agents (get_shift + 100 agents)", get_available)
bench("GET available-agents (limit=1000)", lambda: get_available(1000), n=100)

agents = iter([f"agt_{rnd.randint(1, 50000)}" for _ in range(2000)])
outcomes = {}


def book():
    try:
        storage.book(next(it), next(agents))
        outcomes["201"] = outcomes.get("201", 0) + 1
    except BookingError as e:
        outcomes[type(e).__name__] = outcomes.get(type(e).__name__, 0) + 1


bench("POST assignments (book, transaction complète)", book)
print("  résultats :", outcomes)

with storage.engine.connect() as c:
    shift = storage.get_shift("shf_250000")
    q = ps.AVAILABLE_WITH_QUALIFICATIONS if shift.required_qualifications else ps.AVAILABLE_WITHOUT_QUALIFICATIONS
    plan = c.execute(text("EXPLAIN (ANALYZE, BUFFERS) " + q.text),
                     {"shift_id": shift.id, "start_at": shift.start, "end_at": shift.end, "start_date": shift.start.date(),
                      "first_code": (shift.required_qualifications or [None])[0],
                      "other_codes": list(shift.required_qualifications[1:]), "after": "", "limit": 101}).scalars().all()
    print("\nEXPLAIN ANALYZE (shf_250000) :")
    print("\n".join("  " + line for line in plan ))
