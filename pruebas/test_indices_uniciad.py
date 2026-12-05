"""Pruebas de los índices compuestos y restricciones de unicidad (tarea C4)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select, text
from sqlalchemy.exc import IntegrityError

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import (
    ActividadCronograma,
    EnlaceActividad,
    Planilla,
)
from src.datos.repositorios import (
    guardar_cronograma_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.cronograma import ActividadEntrada
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada


def _proyecto_con_rubro_y_actividad(motor) -> tuple[int, int]:
    proyecto_id = guardar_proyecto(
        motor,
        identificador="OBRA-INDICES",
        nombre="Proyecto índices",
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
                        "RUB-1", "1.1", "Rubro", "m3", Decimal("1"), Decimal("10")
                    )
                ],
            )
        ],
        Decimal("20"),
        proyecto_id=proyecto_id,
    )
    guardar_cronograma_en_bd(
        motor,
        date(2026, 1, 5),
        [ActividadEntrada("RUB-1", "Rubro", 5, Decimal("10"))],
        proyecto_id=proyecto_id,
    )
    with abrir_sesion(motor) as sesion:
        actividad = sesion.scalar(
            select(ActividadCronograma).where(
                ActividadCronograma.cronograma_id
                == sesion.scalar(select(ActividadCronograma.cronograma_id))
            )
        )
        assert actividad is not None
        return proyecto_id, actividad.id


def test_indices_compuestos_creados(tmp_path: Path) -> None:
    """La base debe tener los índices compuestos declarados."""
    motor = inicializar_base_datos(tmp_path / "indices.sqlite")
    try:
        with motor.connect() as conexion:
            nombres = {
                fila[1]
                for fila in conexion.execute(text("PRAGMA index_list('item_presupuesto')"))
            }
            assert "ix_item_presupuesto_proyecto_codigo" in nombres
            nombres_act = {
                fila[1]
                for fila in conexion.execute(
                    text("PRAGMA index_list('actividad_cronograma')")
                )
            }
            assert "ix_actividad_cronograma_cron_item" in nombres_act
    finally:
        motor.dispose()


def test_enlace_duplicado_es_rechazado(tmp_path: Path) -> None:
    """No puede existir dos veces el mismo enlace entre las mismas actividades."""
    motor = inicializar_base_datos(tmp_path / "enlaces.sqlite")
    try:
        _, actividad_id = _proyecto_con_rubro_y_actividad(motor)
        with pytest.raises(IntegrityError):
            with abrir_sesion(motor) as sesion:
                sesion.add(
                    EnlaceActividad(
                        predecesora_id=actividad_id,
                        sucesora_id=actividad_id,
                        tipo_enlace="FS",
                    )
                )
                sesion.flush()
                sesion.add(
                    EnlaceActividad(
                        predecesora_id=actividad_id,
                        sucesora_id=actividad_id,
                        tipo_enlace="FS",
                    )
                )
    finally:
        motor.dispose()


def test_numero_de_planilla_unico_por_proyecto(tmp_path: Path) -> None:
    """Dos planillas con el mismo número en el mismo proyecto deben rechazarse."""
    motor = inicializar_base_datos(tmp_path / "planillas.sqlite")
    try:
        proyecto_id = guardar_proyecto(
            motor,
            identificador="OBRA-PLANILLA",
            nombre="Proyecto planilla",
            ubicacion="Azuay",
            contratista="Constructora",
        )
        with pytest.raises(IntegrityError):
            with abrir_sesion(motor) as sesion:
                sesion.add(Planilla(proyecto_id=proyecto_id, numero=1))
                sesion.flush()
                sesion.add(Planilla(proyecto_id=proyecto_id, numero=1))
    finally:
        motor.dispose()
