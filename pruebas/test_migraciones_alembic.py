"""Pruebas de las migraciones versionadas con Alembic (tarea C3).

Verifican que una base nueva queda versionada y que una base con el esquema
anterior se actualiza sin perder datos.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import text

from alembic.config import Config
from alembic.script import ScriptDirectory

from src.datos.conexion import (
    crear_motor_sqlite,
    inicializar_base_datos,
)
from src.datos.modelos import BaseDeclarativa
from src.datos.repositorios import guardar_formula_en_bd, guardar_proyecto
from src.nucleo.reajuste import TerminoFormulaEntrada

RAIZ = Path(__file__).resolve().parents[1]


def _revision_cabeza() -> str:
    """Lee la última revisión de Alembic para no fijarla en la prueba."""
    configuracion = Config(str(RAIZ / "alembic.ini"))
    configuracion.set_main_option("script_location", str(RAIZ / "alembic"))
    cabeza = ScriptDirectory.from_config(configuracion).get_current_head()
    assert cabeza is not None
    return cabeza


def _columnas(motor, tabla: str) -> set[str]:
    with motor.connect() as conexion:
        return {fila[1] for fila in conexion.execute(text(f"PRAGMA table_info({tabla})"))}


def test_base_nueva_queda_versionada(tmp_path: Path) -> None:
    """Al crear una base debe registrarse la revisión base de Alembic."""
    motor = inicializar_base_datos(tmp_path / "versionada.sqlite")
    try:
        with motor.connect() as conexion:
            version = conexion.execute(text("SELECT version_num FROM alembic_version")).scalar()
        assert version == _revision_cabeza()
    finally:
        motor.dispose()


def test_base_con_esquema_anterior_se_actualiza_sin_perder_datos(tmp_path: Path) -> None:
    """Una base sin la columna nueva debe recuperarla y conservar sus filas."""
    ruta = tmp_path / "esquema_anterior.sqlite"

    motor_viejo = crear_motor_sqlite(ruta)
    BaseDeclarativa.metadata.create_all(motor_viejo)
    try:
        proyecto_id = guardar_proyecto(
            motor_viejo,
            identificador="OBRA-VIEJA",
            nombre="Proyecto anterior",
            ubicacion="Azuay",
            contratista="Constructora",
        )
        guardar_formula_en_bd(
            motor_viejo,
            [TerminoFormulaEntrada("B", "Mano de obra", Decimal("300"))],
            [Decimal("1.000")],
            proyecto_id=proyecto_id,
        )
        try:
            with motor_viejo.begin() as conexion:
                conexion.execute(
                    text("ALTER TABLE formula_polinomica DROP COLUMN costo_directo")
                )
        except Exception:  # pragma: no cover - SQLite antiguo sin DROP COLUMN
            pytest.skip("Esta versión de SQLite no admite DROP COLUMN")
    finally:
        motor_viejo.dispose()

    motor_verificacion = crear_motor_sqlite(ruta)
    try:
        assert "costo_directo" not in _columnas(motor_verificacion, "formula_polinomica")
    finally:
        motor_verificacion.dispose()

    motor_nuevo = inicializar_base_datos(ruta)
    try:
        assert "costo_directo" in _columnas(motor_nuevo, "formula_polinomica")
        with motor_nuevo.connect() as conexion:
            total = conexion.execute(text("SELECT COUNT(*) FROM formula_polinomica")).scalar()
            version = conexion.execute(text("SELECT version_num FROM alembic_version")).scalar()
        assert total == 1
        assert version == _revision_cabeza()
    finally:
        motor_nuevo.dispose()
