"""Pruebas del helper de upsert por clave natural (tarea C6).

Garantizan que la consolidación de los bloques repetidos mantiene el
comportamiento: crear si no existe y actualizar en sitio si ya existe.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import IndicePrecio, Recurso, ValorIndicePrecio
from src.datos.repositorios import (
    crear_indice_precio,
    guardar_recurso,
    guardar_valor_indice_mensual,
    obtener_o_crear_base_default,
)


def test_indice_se_actualiza_sin_duplicarse(tmp_path: Path) -> None:
    """Guardar dos veces el mismo código actualiza el registro existente."""
    motor = inicializar_base_datos(tmp_path / "upsert_indice.sqlite")
    try:
        id_primero = crear_indice_precio(motor, "IPC", "Descripción inicial")
        id_segundo = crear_indice_precio(motor, "IPC", "Descripción actualizada")
        assert id_primero == id_segundo

        with abrir_sesion(motor) as sesion:
            assert sesion.scalar(select(func.count()).select_from(IndicePrecio)) == 1
            indice = sesion.get(IndicePrecio, id_primero)
            assert indice is not None
            assert indice.descripcion == "Descripción actualizada"
    finally:
        motor.dispose()


def test_recurso_se_actualiza_sin_duplicarse(tmp_path: Path) -> None:
    """El recurso conserva su id y toma el nuevo precio."""
    motor = inicializar_base_datos(tmp_path / "upsert_recurso.sqlite")
    try:
        base_id = obtener_o_crear_base_default(motor)
        id_primero = guardar_recurso(
            motor, base_id, "MAT", "MAT-1", "Cemento", "saco", Decimal("8.35")
        )
        id_segundo = guardar_recurso(
            motor, base_id, "MAT", "MAT-1", "Cemento Portland", "saco", Decimal("9.10")
        )
        assert id_primero == id_segundo

        with abrir_sesion(motor) as sesion:
            assert sesion.scalar(select(func.count()).select_from(Recurso)) == 1
            recurso = sesion.get(Recurso, id_primero)
            assert recurso is not None
            assert recurso.precio_base == Decimal("9.100000")
            assert recurso.descripcion == "Cemento Portland"
    finally:
        motor.dispose()


def test_valor_de_indice_se_actualiza_por_terna(tmp_path: Path) -> None:
    """La misma terna (índice, año, mes) no debe duplicarse."""
    motor = inicializar_base_datos(tmp_path / "upsert_valor.sqlite")
    try:
        indice_id = crear_indice_precio(motor, "IPC", "Índice de precios")
        id_primero = guardar_valor_indice_mensual(
            motor, indice_id, 2026, 1, Decimal("100.5")
        )
        id_segundo = guardar_valor_indice_mensual(
            motor, indice_id, 2026, 1, Decimal("101.75")
        )
        assert id_primero == id_segundo

        with abrir_sesion(motor) as sesion:
            assert sesion.scalar(select(func.count()).select_from(ValorIndicePrecio)) == 1
            valor = sesion.get(ValorIndicePrecio, id_primero)
            assert valor is not None
            assert valor.valor == Decimal("101.750000")
    finally:
        motor.dispose()
