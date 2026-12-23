"""Esquema inicial de IguanIA para PostgreSQL y pgvector."""

from pathlib import Path

from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf8")
    op.get_bind().exec_driver_sql(ddl)


def downgrade():
    raise RuntimeError(
        "La migración inicial contiene datos de negocio. Restaura una copia para revertirla."
    )
