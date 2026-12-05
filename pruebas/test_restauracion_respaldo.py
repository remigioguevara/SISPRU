"""Prueba de restauración de respaldo (PC-06).

Una copia que nunca se ha restaurado es una suposición. Esta prueba toma un
respaldo, modifica la base, restaura y verifica que los datos vuelven.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from sqlalchemy import func, select

from src.datos.conexion import (
    abrir_sesion,
    inicializar_base_datos,
    respaldar_base_datos,
)
from src.datos.modelos import Proyecto
from src.datos.repositorios import guardar_proyecto


def _contar_proyectos(ruta: Path) -> int:
    motor = inicializar_base_datos(ruta)
    try:
        with abrir_sesion(motor) as sesion:
            return sesion.scalar(select(func.count()).select_from(Proyecto)) or 0
    finally:
        motor.dispose()


def test_restaurar_un_respaldo_devuelve_los_datos(tmp_path: Path) -> None:
    """El respaldo restaura el estado previo a las modificaciones."""
    ruta = tmp_path / "datos" / "sispru.sqlite"

    # 1. Estado inicial con un proyecto.
    motor = inicializar_base_datos(ruta)
    try:
        guardar_proyecto(
            motor,
            identificador="OBRA-ANTES",
            nombre="Proyecto anterior",
            ubicacion="Azuay",
            contratista="Constructora",
        )
    finally:
        motor.dispose()
    assert _contar_proyectos(ruta) == 1

    # 2. Respaldo.
    respaldo = respaldar_base_datos(ruta, marca="20261205_100000")
    assert respaldo is not None and respaldo.exists()

    # 3. Modificación posterior.
    motor = inicializar_base_datos(ruta)
    try:
        guardar_proyecto(
            motor,
            identificador="OBRA-DESPUES",
            nombre="Proyecto posterior",
            ubicacion="Azuay",
            contratista="Constructora",
        )
    finally:
        motor.dispose()
    assert _contar_proyectos(ruta) == 2

    # 4. Restauración: se reemplaza la base por el respaldo, limpiando WAL.
    for sufijo in ("-wal", "-shm"):
        auxiliar = ruta.with_name(ruta.name + sufijo)
        if auxiliar.exists():
            auxiliar.unlink()
    shutil.copy2(respaldo, ruta)

    # 5. Verificación.
    assert _contar_proyectos(ruta) == 1
    motor = inicializar_base_datos(ruta)
    try:
        with abrir_sesion(motor) as sesion:
            identificador = sesion.scalar(select(Proyecto.identificador))
        assert identificador == "OBRA-ANTES"
    finally:
        motor.dispose()
