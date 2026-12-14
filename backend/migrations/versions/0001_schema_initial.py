"""Schéma initial : agents, qualifications, quarts, affectations et leurs garanties.

Révision : 0001
Précédente : aucune

Idempotente (IF NOT EXISTS) : une base créée avant Alembic, quand l'application créait le schéma
à son démarrage, passe cette migration sans erreur et reçoit simplement la table alembic_version.

Garanties portées par la base (vraies même si on écrit sans passer par l'API) :
    CHECK (assigned_count BETWEEN 0 AND headcount)            jamais plus d'agents que de places
    EXCLUDE USING gist (agent_id WITH =, period WITH &&)      pas deux quarts qui se chevauchent pour un agent
    UNIQUE (shift_id, agent_id)                               pas deux fois le même agent sur un quart
"""

from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None

UPGRADE = """
CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE IF NOT EXISTS agents (
    id   text PRIMARY KEY,
    name text NOT NULL
);

CREATE TABLE IF NOT EXISTS qualifications (
    agent_id   text NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
    code       text NOT NULL,
    expires_on date NOT NULL,
    PRIMARY KEY (agent_id, code)
);
-- « qui détient CODE ? », parcouru DANS L'ORDRE des agent_id : la pagination s'arrête dès que la
-- page est pleine. expires_on est inclus dans l'index (pas besoin de lire la table).
DROP INDEX IF EXISTS ix_qualifications_code_expiry;
CREATE INDEX IF NOT EXISTS ix_qualifications_code_agent ON qualifications (code, agent_id) INCLUDE (expires_on);

CREATE TABLE IF NOT EXISTS shifts (
    id             text PRIMARY KEY,
    site           text NOT NULL,
    start_at       timestamptz NOT NULL,
    end_at         timestamptz NOT NULL,
    headcount      integer NOT NULL CHECK (headcount >= 1),
    assigned_count integer NOT NULL DEFAULT 0,
    CONSTRAINT shifts_end_after_start CHECK (end_at > start_at),
    CONSTRAINT shifts_not_overbooked CHECK (assigned_count BETWEEN 0 AND headcount)
);

CREATE TABLE IF NOT EXISTS shift_required_qualifications (
    shift_id text NOT NULL REFERENCES shifts (id) ON DELETE CASCADE,
    code     text NOT NULL,
    position smallint NOT NULL,
    PRIMARY KEY (shift_id, code)
);

CREATE SEQUENCE IF NOT EXISTS assignment_number_seq;

CREATE TABLE IF NOT EXISTS assignments (
    id       text PRIMARY KEY DEFAULT 'asg_' || nextval('assignment_number_seq'),
    shift_id text NOT NULL REFERENCES shifts (id) ON DELETE CASCADE,
    agent_id text NOT NULL REFERENCES agents (id) ON DELETE CASCADE,
    period   tstzrange NOT NULL,   -- copie de [start_at, end_at) du quart : chevauchement sans jointure
    CONSTRAINT assignments_shift_agent_unique UNIQUE (shift_id, agent_id),
    -- L'index GiST créé par la contrainte sert aussi à la recherche de disponibilité
    -- (agent_id = ? AND period && ?).
    CONSTRAINT assignments_no_overlap EXCLUDE USING gist (agent_id WITH =, period WITH &&)
);
CREATE INDEX IF NOT EXISTS ix_assignments_shift ON assignments (shift_id);
-- « qui travaille pendant [début, fin) ? » sans connaître l'agent
CREATE INDEX IF NOT EXISTS ix_assignments_period ON assignments USING gist (period);
"""

DOWNGRADE = """
DROP TABLE IF EXISTS assignments, shift_required_qualifications, shifts, qualifications, agents;
DROP SEQUENCE IF EXISTS assignment_number_seq;
"""


def upgrade() -> None:
    op.get_bind().exec_driver_sql(UPGRADE)


def downgrade() -> None:
    op.get_bind().exec_driver_sql(DOWNGRADE)
