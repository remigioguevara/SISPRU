"""Pruebas de la configuración de conexión SQLite y de las copias de seguridad.

Cubren las tareas C1 y C2 del plan: espera ante bloqueos, sincronización,
versión de esquema y respaldo automático con rotación.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import text

from src.datos.conexion import (
    MAXIMO_RESPALDOS,
    TIEMPO_ESPERA_BLOQUEO_MS,
    VERSION_ESQUEMA,
    inicializar_base_datos,
    respaldar_base_datos,
)
from src.datos.repositorios import guardar_proyecto


def test_pragmas_de_conexion_configurados(tmp_path: Path) -> None:
    """La conexión debe esperar ante bloqueos y no arriesgar el WAL."""
    motor = inicializar_base_datos(tmp_path / "pragmas.sqlite")
    try:
        with motor.connect() as conexion:
            assert conexion.execute(text("PRAGMA busy_timeout")).scalar() == (
                TIEMPO_ESPERA_BLOQUEO_MS
            )
            assert conexion.execute(text("PRAGMA foreign_keys")).scalar() == 1
            assert conexion.execute(text("PRAGMA journal_mode")).scalar().lower() == "wal"
            assert conexion.execute(text("PRAGMA user_version")).scalar() == VERSION_ESQUEMA
    finally:
        motor.dispose()


def test_respaldo_copia_el_contenido_real(tmp_path: Path) -> None:
    """El respaldo debe contener los datos guardados, no un archivo vacío."""
    ruta = tmp_path / "datos" / "sispru.sqlite"
    motor = inicializar_base_datos(ruta)
    try:
        guardar_proyecto(
            motor,
            identificador="OBRA-RESPALDO",
            nombre="Proyecto respaldado",
            ubicacion="Azuay",
            contratista="Constructora",
        )
    finally:
        motor.dispose()

    respaldo = respaldar_base_datos(ruta, marca="20261205_120000")
    assert respaldo is not None
    assert respaldo.exists()

    motor_respaldo = inicializar_base_datos(respaldo)
    try:
        with motor_respaldo.connect() as conexion:
            total = conexion.execute(text("SELECT COUNT(*) FROM proyecto")).scalar()
        assert total == 1
    finally:
        motor_respaldo.dispose()


def test_respaldo_rota_y_conserva_los_ultimos(tmp_path: Path) -> None:
    """No deben acumularse respaldos sin límite."""
    ruta = tmp_path / "datos" / "sispru.sqlite"
    motor = inicializar_base_datos(ruta)
    motor.dispose()

    for indice in range(MAXIMO_RESPALDOS + 3):
        respaldar_base_datos(ruta, marca=f"20261205_1200{indice:02d}")

    respaldos = sorted((tmp_path / "datos" / "respaldos").glob("sispru_*.sqlite"))
    assert len(respaldos) == MAXIMO_RESPALDOS


def test_respaldo_sin_base_no_falla(tmp_path: Path) -> None:
    """Sin archivo de base no hay respaldo, pero tampoco error."""
    assert respaldar_base_datos(tmp_path / "inexistente.sqlite") is None
