"""Retire l'index redondant ix_assignments_shift.

Révision : 0002
Précédente : 0001

La contrainte UNIQUE (shift_id, agent_id) crée déjà un index B-tree qui commence par shift_id :
il sert les recherches « affectations d'un quart ». Le second index ne faisait que ralentir
chaque INSERT et occuper de la place.

En production, sur une grosse table, on créerait ou supprimerait un index avec CONCURRENTLY
(sans bloquer les écritures) ; ce mot-clé est interdit dans une transaction, il faudrait alors
une migration exécutée hors transaction (op.get_context().autocommit_block()).
"""

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_assignments_shift")


def downgrade() -> None:
    op.execute("CREATE INDEX IF NOT EXISTS ix_assignments_shift ON assignments (shift_id)")
