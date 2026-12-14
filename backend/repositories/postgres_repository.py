"""Dépôt PostgreSQL pour la production (50 000 agents, 500 000 quarts, millions d'affectations).

Différence avec les autres stockages : on ne charge JAMAIS tout le planning. Chaque endpoint fait
une ou quelques requêtes indexées, et c'est la base qui garantit les règles en cas de concurrence.

Schéma (pensé pour les requêtes, pas calqué sur les classes), créé par les migrations
(migrations/versions/, appliquées par python -m database.migrate) :
    agents(id, name)
    qualifications(agent_id, code, expires_on)          index (code, agent_id) INCLUDE (expires_on)
    shifts(id, site, start_at, end_at, headcount, assigned_count)
    shift_required_qualifications(shift_id, code, position)
    assignments(id, shift_id, agent_id, period)         period = [début, fin) du quart, copié
                                                        index GiST (agent_id, period) et GiST (period)
Au démarrage, l'application vérifie seulement que la base est à la dernière migration (create_repository).

Garanties de la base :
    - CHECK (assigned_count <= headcount)   : jamais plus d'agents que de places
    - EXCLUDE USING gist (agent_id WITH =, period WITH &&)
                                            : un agent ne peut pas avoir deux quarts qui se chevauchent
    - UNIQUE (shift_id, agent_id)           : pas deux fois le même agent sur un quart

Réservation (book) : UNE transaction
    1. SELECT ... FROM shifts  WHERE id = :shift FOR UPDATE NOWAIT   (verrou de la ligne du quart)
    2. SELECT ... FROM agents  WHERE id = :agent FOR UPDATE NOWAIT   (verrou de la ligne de l'agent)
       NOWAIT : si une autre transaction tient déjà le verrou, on échoue tout de suite (409)
       au lieu d'attendre. Les réservations sur d'AUTRES quarts et d'AUTRES agents passent en parallèle.
    3. vérifications (places, qualifications, chevauchement) -> 409 / 422
    4. UPDATE shifts SET assigned_count = assigned_count + 1 WHERE ... AND assigned_count < headcount
    5. INSERT INTO assignments ... RETURNING id
Si deux requêtes visent la dernière place : la seconde ne peut pas prendre le verrou (409), ou, si
la première a déjà validé, elle voit le quart complet (409). Les contraintes restent un filet de
sécurité si quelqu'un écrit dans la base sans passer par ce code.
"""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar, Token
import time
from datetime import datetime, timezone
from typing import Any, Iterator

from sqlalchemy import text
from sqlalchemy.engine import URL, Connection, make_url
from sqlalchemy.exc import DBAPIError

from database import SCHEMA_NAME, app_schema
from database.engine import create_engine
from models import (
    Agent,
    AgentNotFoundError,
    AgentPage,
    AgentRef,
    AgentUnavailableError,
    Assignment,
    BookingConflictError,
    Qualification,
    Schedule,
    Shift,
    ShiftFullError,
    ShiftNotFoundError,
)

from .base import ScheduleRepository

# Codes d'erreur PostgreSQL (SQLSTATE)
LOCK_NOT_AVAILABLE = "55P03"   # FOR UPDATE NOWAIT : ligne déjà verrouillée
EXCLUSION_VIOLATION = "23P01"  # chevauchement refusé par la contrainte EXCLUDE
UNIQUE_VIOLATION = "23505"
CHECK_VIOLATION = "23514"      # assigned_count > headcount
CODE_COUNTS_TTL = 60.0       # secondes : effectifs par qualification gardés en mémoire

# Disponibilité : une requête paginée par curseur. Le parcours se fait dans l'ordre des id et
# s'arrête dès que `limit` agents sont trouvés : le coût dépend de la taille de la PAGE, pas du
# nombre total d'agents.
NOT_BUSY = """
  AND NOT EXISTS (                                   -- aucun quart qui chevauche (celui-ci compris)
      SELECT 1 FROM assignments a
      WHERE a.agent_id = {agent} AND a.period && tstzrange(:start_at, :end_at))
"""

# Avec qualifications : on parcourt l'index (code, agent_id) de la PREMIÈRE qualification exigée
# (la plus rare, choisie par l'appelant), puis on vérifie les autres par la clé primaire (agent_id, code).
# Sous-requête SCALAIRE corrélée (count = nombre de codes) : PostgreSQL l'exécute candidat par candidat
# avec la clé primaire. La forme NOT EXISTS (unnest … NOT EXISTS …) était « décorrélée » par le planificateur
# en un tri de TOUTE la table qualifications : 4,2 s sur 3 M d'affectations, contre quelques ms ici.
AVAILABLE_WITH_QUALIFICATIONS = text("""
SELECT ag.id, ag.name
FROM qualifications q
JOIN agents ag ON ag.id = q.agent_id
WHERE q.code = :first_code
  AND q.expires_on >= :start_date
  AND q.agent_id > :after
  AND (SELECT count(*) FROM qualifications q2        -- les autres qualifications exigées, valides
       WHERE q2.agent_id = q.agent_id
         AND q2.code = ANY(CAST(:other_codes AS text[]))
         AND q2.expires_on >= :start_date) = cardinality(CAST(:other_codes AS text[]))
""" + NOT_BUSY.format(agent="q.agent_id") + """
ORDER BY q.agent_id
LIMIT :limit
""")

AVAILABLE_WITHOUT_QUALIFICATIONS = text("""
SELECT ag.id, ag.name
FROM agents ag
WHERE ag.id > :after
""" + NOT_BUSY.format(agent="ag.id") + """
ORDER BY ag.id
LIMIT :limit
""")


def utc_date(value: datetime):
    """Date (UTC) à laquelle les qualifications doivent encore être valides : le début du quart
    (énoncé : « expiresOn on or after the shift's start »)."""
    return value.astimezone(timezone.utc).date()


def sqlstate(error: DBAPIError) -> str | None:
    return getattr(error.orig, "sqlstate", None)


class PostgresRepository(ScheduleRepository):
    kind = "postgres"
    label = "PostgreSQL"
    atomicity = (
        "transaction + verrous de ligne FOR UPDATE NOWAIT (quart et agent) + contraintes "
        "CHECK et EXCLUDE : une réservation concurrente échoue immédiatement"
    )
    supports_multiple_writers = True

    def __init__(self, url: str | URL, schema: str | None = None) -> None:
        """Ne crée rien dans la base : le schéma vient des migrations (python -m database.migrate).
        schema : schéma par défaut (DB_SCHEMA, sinon le premier de DB_SCHEMAS, sinon public)."""
        self.url = make_url(url)
        self._default_schema = schema if schema is not None else app_schema()
        self._request_schema: ContextVar[str | None] = ContextVar(
            f"postgres_schema_{id(self)}", default=None
        )
        self.engine = create_engine(self.url, self._default_schema)
        self._code_counts: dict[str, dict[str, int]] = {}
        self._code_counts_at: dict[str, float] = {}

    @property
    def schema(self) -> str:
        return self._request_schema.get() or self._default_schema

    def set_request_schema(self, schema: str) -> Token[str | None]:
        if not SCHEMA_NAME.fullmatch(schema):
            raise ValueError(f"Nom de schéma invalide : {schema!r}")
        return self._request_schema.set(schema)

    def reset_request_schema(self, token: Token[str | None]) -> None:
        self._request_schema.reset(token)

    @property
    def tenant(self) -> str:
        return self.schema

    @contextmanager
    def _connection(self, *, write: bool = False) -> Iterator[Connection]:
        manager = self.engine.begin() if write else self.engine.connect()
        with manager as conn:
            search_path = "public" if self.schema == "public" else f"{self.schema}, public"
            conn.execute(
                text("SELECT set_config('search_path', :search_path, true)"),
                {"search_path": search_path},
            )
            yield conn

    # ------------------------------------------------------------------ lecture
    @staticmethod
    def _shift_from_row(conn: Connection, row: Any) -> Shift:
        codes = conn.execute(
            text("SELECT code FROM shift_required_qualifications WHERE shift_id = :id ORDER BY position"),
            {"id": row.id},
        ).scalars().all()
        return Shift(
            id=row.id,
            site=row.site,
            start=row.start_at.astimezone(timezone.utc),
            end=row.end_at.astimezone(timezone.utc),
            required_qualifications=list(codes),
            headcount=row.headcount,
        )

    def get_shift(self, shift_id: str) -> Shift | None:
        with self._connection() as conn:
            row = conn.execute(
                text("SELECT id, site, start_at, end_at, headcount FROM shifts WHERE id = :id"), {"id": shift_id}
            ).first()
            return self._shift_from_row(conn, row) if row else None

    def _rarest_first(self, conn: Connection, codes: list[str]) -> list[str]:
        """Codes du moins détenu au plus détenu : la requête parcourt l'index du premier, donc moins de candidats.
        Les effectifs par code changent lentement : recalculés au plus toutes les CODE_COUNTS_TTL secondes."""
        if len(codes) < 2:
            return codes
        schema = self.schema
        if time.monotonic() - self._code_counts_at.get(schema, float("-inf")) > CODE_COUNTS_TTL:
            self._code_counts[schema] = dict(conn.execute(
                text("SELECT code, count(*) FROM qualifications GROUP BY code")).all())
            self._code_counts_at[schema] = time.monotonic()
        return sorted(codes, key=lambda code: self._code_counts.get(schema, {}).get(code, 0))

    def available_agents(self, shift: Shift, limit: int, after: str | None = None) -> AgentPage:
        with self._connection() as conn:
            codes = self._rarest_first(conn, list(shift.required_qualifications))
            params = {
                "shift_id": shift.id,
                "start_at": shift.start,
                "end_at": shift.end,
                "start_date": utc_date(shift.start),
                "first_code": codes[0] if codes else None,
                "other_codes": codes[1:],
                "after": after or "",
                "limit": limit + 1,   # une ligne de plus : savoir s'il existe une page suivante
            }
            query = AVAILABLE_WITH_QUALIFICATIONS if codes else AVAILABLE_WITHOUT_QUALIFICATIONS
            rows = conn.execute(query, params).all()
        items = [AgentRef(r.id, r.name) for r in rows[:limit]]
        return AgentPage(items=items, next_cursor=items[-1].id if len(rows) > limit else None)

    # ------------------------------------------------------------------ réservation
    def book(self, shift_id: str, agent_id: str) -> Assignment:
        try:
            with self._connection(write=True) as conn:   # COMMIT à la sortie, ROLLBACK sur exception
                return self._book(conn, shift_id, agent_id)
        except DBAPIError as e:
            state = sqlstate(e)
            if state == LOCK_NOT_AVAILABLE:
                raise BookingConflictError(
                    "Une autre réservation est en cours sur ce quart ou pour cet agent : réessayez"
                ) from e
            if state == CHECK_VIOLATION:
                raise ShiftFullError(f"Le quart {shift_id} est complet") from e
            if state in (EXCLUSION_VIOLATION, UNIQUE_VIOLATION):
                raise AgentUnavailableError(
                    f"L'agent {agent_id} a déjà un quart qui chevauche {shift_id}"
                ) from e
            raise

    def _book(self, conn: Connection, shift_id: str, agent_id: str) -> Assignment:
        # 1. Verrou de la ligne du quart (sans attendre)
        shift = conn.execute(text("""
            SELECT id, start_at, end_at, headcount, assigned_count
            FROM shifts WHERE id = :id
            FOR UPDATE NOWAIT"""), {"id": shift_id}).first()
        if shift is None:
            raise ShiftNotFoundError(f"Quart introuvable : {shift_id}")

        # 2. Verrou de la ligne de l'agent (sans attendre) : deux réservations du même agent sur
        #    deux quarts qui se chevauchent ne peuvent pas se croiser
        agent = conn.execute(
            text("SELECT id, name FROM agents WHERE id = :id FOR UPDATE NOWAIT"), {"id": agent_id}
        ).first()
        if agent is None:
            raise AgentNotFoundError(f"Agent introuvable : {agent_id}")

        # 3. Places (409), puis disponibilité de l'agent (422) : même ordre que Schedule.book
        if shift.assigned_count >= shift.headcount:
            raise ShiftFullError(f"Le quart {shift_id} est complet ({shift.headcount}/{shift.headcount})")

        missing = conn.execute(text("""
            SELECT r.code
            FROM shift_required_qualifications r
            WHERE r.shift_id = :shift_id
              AND NOT EXISTS (SELECT 1 FROM qualifications q
                              WHERE q.agent_id = :agent_id AND q.code = r.code AND q.expires_on >= :start_date)
            ORDER BY r.position"""),
            {"shift_id": shift_id, "agent_id": agent_id, "start_date": utc_date(shift.start_at)},
        ).scalars().all()
        if missing:
            raise AgentUnavailableError(
                f"{agent.name} n'est pas disponible pour {shift_id} : "
                f"Qualification manquante ou expirée : {', '.join(missing)}"
            )

        busy = conn.execute(text("""
            SELECT shift_id FROM assignments
            WHERE agent_id = :agent_id AND period && tstzrange(:start_at, :end_at)
            LIMIT 1"""),
            {"agent_id": agent_id, "start_at": shift.start_at, "end_at": shift.end_at},
        ).scalar()
        if busy == shift_id:
            raise AgentUnavailableError(f"{agent.name} n'est pas disponible pour {shift_id} : Déjà affecté au quart {shift_id}")
        if busy is not None:
            raise AgentUnavailableError(
                f"{agent.name} n'est pas disponible pour {shift_id} : Déjà affecté au quart {busy}, qui chevauche {shift_id}"
            )

        # 4. Écriture conditionnelle : même sans le verrou, la condition et le CHECK empêchent le surbooking
        updated = conn.execute(text("""
            UPDATE shifts SET assigned_count = assigned_count + 1
            WHERE id = :id AND assigned_count < headcount"""), {"id": shift_id}).rowcount
        if updated != 1:
            raise ShiftFullError(f"Le quart {shift_id} est complet")

        # 5. Affectation ; l'id vient de la séquence (aucun « max + 1 », aucune collision entre instances)
        new_id = conn.execute(text("""
            INSERT INTO assignments (shift_id, agent_id, period)
            VALUES (:shift_id, :agent_id, tstzrange(:start_at, :end_at))
            RETURNING id"""),
            {"shift_id": shift_id, "agent_id": agent_id, "start_at": shift.start_at, "end_at": shift.end_at},
        ).scalar_one()
        return Assignment(id=new_id, shift_id=shift_id, agent_id=agent_id)

    # ------------------------------------------------------------------ initialisation / export
    def is_empty(self) -> bool:
        with self._connection() as conn:
            return not conn.execute(text(
                "SELECT EXISTS (SELECT 1 FROM agents) OR EXISTS (SELECT 1 FROM shifts)"
            )).scalar_one()

    def load(self) -> Schedule:
        """Export complet (tests, outils). Jamais appelé par les endpoints."""
        with self._connection() as conn:
            quals: dict[str, list[Qualification]] = {}
            for r in conn.execute(text("SELECT agent_id, code, expires_on FROM qualifications ORDER BY agent_id, code")):
                quals.setdefault(r.agent_id, []).append(Qualification(r.agent_id, r.code, r.expires_on))
            required: dict[str, list[str]] = {}
            for r in conn.execute(text("SELECT shift_id, code FROM shift_required_qualifications ORDER BY shift_id, position")):
                required.setdefault(r.shift_id, []).append(r.code)
            return Schedule(
                agents=[Agent(r.id, r.name, quals.get(r.id, []))
                        for r in conn.execute(text("SELECT id, name FROM agents ORDER BY id"))],
                shifts=[Shift(r.id, r.site, r.start_at.astimezone(timezone.utc),
                              r.end_at.astimezone(timezone.utc), required.get(r.id, []), r.headcount)
                        for r in conn.execute(text("SELECT id, site, start_at, end_at, headcount FROM shifts ORDER BY id"))],
                assignments=[Assignment(r.id, r.shift_id, r.agent_id)
                             for r in conn.execute(text("SELECT id, shift_id, agent_id FROM assignments ORDER BY id"))],
            )

    def replace_all(self, schedule: Schedule) -> None:
        shifts_by_id = {s.id: s for s in schedule.shifts}
        with self._connection(write=True) as conn:   # tout ou rien
            conn.execute(text(
                "TRUNCATE assignments, shift_required_qualifications, shifts, qualifications, agents"
            ))

            def insert(sql: str, rows: list[dict[str, Any]]) -> None:
                if rows:
                    conn.execute(text(sql), rows)   # executemany par lot

            insert("INSERT INTO agents (id, name) VALUES (:id, :name)",
                   [{"id": a.id, "name": a.name} for a in schedule.agents])
            insert("INSERT INTO qualifications (agent_id, code, expires_on) VALUES (:agent_id, :code, :expires_on)",
                   [{"agent_id": q.agent_id, "code": q.code, "expires_on": q.expires_on}
                    for a in schedule.agents for q in a.qualifications])
            insert("""INSERT INTO shifts (id, site, start_at, end_at, headcount)
                      VALUES (:id, :site, :start_at, :end_at, :headcount)""",
                   [{"id": s.id, "site": s.site, "start_at": s.start, "end_at": s.end, "headcount": s.headcount}
                    for s in schedule.shifts])
            insert("INSERT INTO shift_required_qualifications (shift_id, code, position) VALUES (:shift_id, :code, :position)",
                   [{"shift_id": s.id, "code": c, "position": i}
                    for s in schedule.shifts for i, c in enumerate(s.required_qualifications)])
            insert("""INSERT INTO assignments (id, shift_id, agent_id, period)
                      VALUES (:id, :shift_id, :agent_id, tstzrange(:start_at, :end_at))""",
                   [{"id": a.id, "shift_id": a.shift_id, "agent_id": a.agent_id,
                     "start_at": shifts_by_id[a.shift_id].start, "end_at": shifts_by_id[a.shift_id].end}
                    for a in schedule.assignments])

            # Compteurs de places et séquence des ids, cohérents avec les données importées
            conn.execute(text("""
                UPDATE shifts s SET assigned_count = c.n
                FROM (SELECT shift_id, count(*) AS n FROM assignments GROUP BY shift_id) c
                WHERE c.shift_id = s.id"""))
            conn.execute(text("""
                SELECT setval('assignment_number_seq',
                              GREATEST(1, COALESCE(MAX(substring(id FROM '^asg_([0-9]+)$')::bigint), 0)),
                              COALESCE(MAX(substring(id FROM '^asg_([0-9]+)$')::bigint), 0) > 0)
                FROM assignments"""))

    def location(self) -> str:
        port = f":{self.url.port}" if self.url.port else ""
        schema = "" if self.schema == "public" else f" (schéma {self.schema})"
        return f"{self.url.host}{port}/{self.url.database}{schema}"   # jamais le mot de passe
