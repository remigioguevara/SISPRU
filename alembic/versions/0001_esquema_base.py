"""Esquema base de SISPRU (revisión inicial).

Crea todas las tablas declaradas en el modelo ORM. Es idempotente: en bases ya
existentes ``create_all`` no hace nada y la revisión solo queda registrada, de
modo que las migraciones posteriores puedan aplicarse sobre ellas.
"""

from __future__ import annotations

from alembic import op

from src.datos.modelos import BaseDeclarativa

revision = "0001_base"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Crea el esquema completo si no existe."""
    BaseDeclarativa.metadata.create_all(bind=op.get_bind())


def downgrade() -> None:
    """Elimina todas las tablas del esquema."""
    BaseDeclarativa.metadata.drop_all(bind=op.get_bind())
