"""Disciplinas de ingeniería jerárquicas y clasificación múltiple de rubros.

Un rubro puede pertenecer a varias disciplinas (pozo de revisión, desalojo,
excavación). La jerarquía permite especialidades: ``ELECTRICA.DISTRIBUCION``.
"""

from __future__ import annotations

import sqlalchemy as sa
from alembic import op
from sqlalchemy import text

revision = "0003_disciplinas"
down_revision = "0002_columnas_fase11"
branch_labels = None
depends_on = None

SEMILLA = (
    ("CIVIL", "Obra civil", None, 0),
    ("CIVIL.ESTRUCTURAS", "Estructuras", "CIVIL", 1),
    ("CIVIL.MOVIMIENTO_TIERRA", "Movimiento de tierras", "CIVIL", 2),
    ("CIVIL.ACABADOS", "Acabados", "CIVIL", 3),
    ("ELECTRICA", "Eléctrica", None, 1),
    ("ELECTRICA.DISTRIBUCION", "Distribución", "ELECTRICA", 1),
    ("ELECTRICA.INSTALACIONES_INTERIORES", "Instalaciones interiores", "ELECTRICA", 2),
    ("ELECTRICA.PUESTA_A_TIERRA", "Puesta a tierra", "ELECTRICA", 3),
    ("TELECOM", "Telecomunicaciones", None, 2),
    ("TELECOM.FIBRA_OPTICA", "Fibra óptica", "TELECOM", 1),
    ("TELECOM.COMUNICACIONES", "Comunicaciones", "TELECOM", 2),
    ("TELECOM.DATOS", "Datos", "TELECOM", 3),
)


def _tablas(conexion) -> set[str]:
    return set(sa.inspect(conexion).get_table_names())


def _columnas(conexion, tabla: str) -> set[str]:
    return {columna["name"] for columna in sa.inspect(conexion).get_columns(tabla)}


def upgrade() -> None:
    conexion = op.get_bind()
    tablas = _tablas(conexion)

    if "disciplina" not in tablas:
        op.create_table(
            "disciplina",
            sa.Column("id", sa.Integer, primary_key=True, autoincrement=True),
            sa.Column("codigo", sa.String(96), nullable=False),
            sa.Column("nombre", sa.String(128), nullable=False),
            sa.Column(
                "padre_id",
                sa.Integer,
                sa.ForeignKey("disciplina.id", ondelete="SET NULL"),
                nullable=True,
            ),
            sa.Column("orden", sa.Integer, nullable=False, server_default="0"),
        )
        op.create_index("ix_disciplina_codigo", "disciplina", ["codigo"], unique=True)
        op.create_index("ix_disciplina_padre", "disciplina", ["padre_id"])
    elif "padre_id" not in _columnas(conexion, "disciplina"):
        op.add_column("disciplina", sa.Column("padre_id", sa.Integer, nullable=True))

    for codigo, nombre, padre, orden in SEMILLA:
        conexion.execute(
            text(
                "INSERT INTO disciplina (codigo, nombre, padre_id, orden) "
                "SELECT :codigo, :nombre, "
                "(SELECT id FROM disciplina WHERE codigo = :padre), :orden "
                "WHERE NOT EXISTS (SELECT 1 FROM disciplina WHERE codigo = :codigo)"
            ),
            {"codigo": codigo, "nombre": nombre, "padre": padre, "orden": orden},
        )

    if "apu_disciplina" not in tablas:
        op.create_table(
            "apu_disciplina",
            sa.Column(
                "apu_id",
                sa.Integer,
                sa.ForeignKey("analisis_precio_unitario.id", ondelete="CASCADE"),
                primary_key=True,
            ),
            sa.Column(
                "disciplina_id",
                sa.Integer,
                sa.ForeignKey("disciplina.id", ondelete="CASCADE"),
                primary_key=True,
            ),
        )

    if "proyecto" in tablas and "disciplina" not in _columnas(conexion, "proyecto"):
        op.add_column(
            "proyecto",
            sa.Column(
                "disciplina", sa.String(32), nullable=False, server_default="CIVIL"
            ),
        )


def downgrade() -> None:
    """Elimina las tablas nuevas; la columna de proyecto se conserva (SQLite)."""
    conexion = op.get_bind()
    tablas = _tablas(conexion)
    if "apu_disciplina" in tablas:
        op.drop_table("apu_disciplina")
    if "disciplina" in tablas:
        op.drop_index("ix_disciplina_padre", table_name="disciplina")
        op.drop_index("ix_disciplina_codigo", table_name="disciplina")
        op.drop_table("disciplina")
