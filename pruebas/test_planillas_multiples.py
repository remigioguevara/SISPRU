"""Pruebas de planillas múltiples por proyecto (PC-01)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import (
    guardar_planilla_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
    listar_numeros_planilla,
    siguiente_numero_planilla,
)
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada


def _proyecto_con_rubro(motor) -> int:
    proyecto_id = guardar_proyecto(
        motor,
        identificador="OBRA-MULTI",
        nombre="Proyecto multi planilla",
        ubicacion="Azuay",
        contratista="Constructora",
    )
    guardar_presupuesto_en_bd(
        motor,
        [
            CapituloEntrada(
                codigo="01",
                descripcion="OBRA",
                items=[
                    ItemPresupuestoEntrada(
                        "RUB-1", "1.1", "Rubro uno", "m3", Decimal("1"), Decimal("10")
                    )
                ],
            )
        ],
        Decimal("20"),
        proyecto_id=proyecto_id,
    )
    return proyecto_id


def test_numeros_de_planilla_en_repositorio(tmp_path: Path) -> None:
    """El repositorio enumera y calcula el siguiente número libre."""
    motor = inicializar_base_datos(tmp_path / "multi_repo.sqlite")
    try:
        proyecto_id = _proyecto_con_rubro(motor)
        assert listar_numeros_planilla(motor, proyecto_id=proyecto_id) == []
        assert siguiente_numero_planilla(motor, proyecto_id=proyecto_id) == 1

        guardar_planilla_en_bd(
            motor, 1, [("RUB-1", Decimal("1"), Decimal("10"))], proyecto_id=proyecto_id
        )
        guardar_planilla_en_bd(
            motor, 2, [("RUB-1", Decimal("2"), Decimal("10"))], proyecto_id=proyecto_id
        )

        assert listar_numeros_planilla(motor, proyecto_id=proyecto_id) == [1, 2]
        assert siguiente_numero_planilla(motor, proyecto_id=proyecto_id) == 3
    finally:
        motor.dispose()


def test_dos_planillas_independientes_en_la_interfaz(qtbot, tmp_path: Path) -> None:
    """Guardar la planilla 1, crear la 2 y recuperarlas por separado."""
    motor = inicializar_base_datos(tmp_path / "multi_ui.sqlite")
    try:
        primera = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(primera)
        primera.aceptar_datos_de_ejemplo()

        assert primera.mod_reajuste.numero_planilla == 1
        filas_planilla_uno = primera.mod_reajuste.tabla_planilla.rowCount()
        assert filas_planilla_uno > 0
        primera.guardar_todo_en_bd()

        primera.mod_reajuste.btn_nueva_planilla.click()
        assert primera.mod_reajuste.numero_planilla == 2
        assert primera.mod_reajuste.tabla_planilla.rowCount() == 0
        primera.guardar_todo_en_bd()

        assert listar_numeros_planilla(
            motor, proyecto_id=primera._proyecto_activo_id
        ) == [1, 2]

        segunda = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(segunda)
        # Al abrir se carga la última planilla (la 2, vacía).
        assert segunda.mod_reajuste.numero_planilla == 2
        assert segunda.mod_reajuste.tabla_planilla.rowCount() == 0

        segunda.mod_reajuste.spin_planilla.setValue(1)
        assert segunda.mod_reajuste.numero_planilla == 1
        assert segunda.mod_reajuste.tabla_planilla.rowCount() == filas_planilla_uno
    finally:
        motor.dispose()
