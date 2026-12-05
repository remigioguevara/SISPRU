"""Columnas agregadas en la Fase 11 (revisión heredada del ALTER manual).

Absorbe el diccionario que antes vivía en ``src/datos/conexion.py`` y que se
aplicaba en cada arranque. La migración es idempotente: comprueba cada columna
antes de agregarla, porque las bases nuevas ya las traen de ``create_all`` y las
antiguas pueden tener solo una parte.
"""

from __future__ import annotations

from alembic import op
from sqlalchemy import text

revision = "0002_columnas_fase11"
down_revision = "0001_base"
branch_labels = None
depends_on = None

COLUMNAS = {
    "proyecto": [
        ("codigo_cpc", "VARCHAR(32) NOT NULL DEFAULT ''"),
        ("regimen", "VARCHAR(32) NOT NULL DEFAULT 'OBRA_PUBLICA'"),
        ("tipo_procedimiento", "VARCHAR(32) NOT NULL DEFAULT 'LICITACION_OBRA'"),
        ("fecha_cierre_oferta", "DATE"),
        ("fecha_base_b0", "DATE"),
        ("porcentaje_vae_meta", "NUMERIC(18, 6) NOT NULL DEFAULT 0"),
        ("renuncia_reajuste", "BOOLEAN NOT NULL DEFAULT 0"),
    ],
    "planilla": [
        ("estado_reajuste", "VARCHAR(16) NOT NULL DEFAULT 'PROVISIONAL'"),
        ("fecha_pago_efectiva", "DATE"),
        ("porcentaje_anticipo", "NUMERIC(18, 6) NOT NULL DEFAULT 0"),
        ("valor_base_p0", "NUMERIC(18, 6) NOT NULL DEFAULT 0"),
        ("causa_retraso", "VARCHAR(32) NOT NULL DEFAULT 'NINGUNA'"),
        ("dias_retraso", "INTEGER NOT NULL DEFAULT 0"),
        ("monto_obligacion_incumplida", "NUMERIC(18, 6) NOT NULL DEFAULT 0"),
    ],
    "item_planilla": [
        ("tipo_variacion", "VARCHAR(32) NOT NULL DEFAULT 'CONTRACTUAL'"),
    ],
    "formula_polinomica": [
        ("costo_directo", "NUMERIC(18, 6) NOT NULL DEFAULT 0"),
    ],
}


def upgrade() -> None:
    """Agrega las columnas que falten en cada tabla existente."""
    conexion = op.get_bind()
    for tabla, columnas in COLUMNAS.items():
        filas = conexion.execute(text(f"PRAGMA table_info({tabla})")).fetchall()
        if not filas:
            continue
        existentes = {fila[1] for fila in filas}
        for nombre, definicion in columnas:
            if nombre not in existentes:
                conexion.execute(
                    text(f"ALTER TABLE {tabla} ADD COLUMN {nombre} {definicion}")
                )


def downgrade() -> None:
    """No elimina columnas: SQLite no soporta ``DROP COLUMN`` de forma general."""
    return None
