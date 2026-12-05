"""Prueba de rendimiento: la carga de APUs no debe generar N+1 consultas (C5)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sqlalchemy import event

from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import (
    guardar_apu_en_bd,
    guardar_recurso,
    listar_apus,
    obtener_o_crear_base_default,
)
from src.nucleo.apu import LineaApuEntrada, calcular_apu


def test_listar_apus_usa_pocas_consultas(tmp_path: Path) -> None:
    """Listar 5 APUs con componentes y recursos no debe hacer una consulta por fila."""
    motor = inicializar_base_datos(tmp_path / "consultas.sqlite")
    try:
        base_id = obtener_o_crear_base_default(motor)
        for recurso in range(3):
            guardar_recurso(
                motor,
                base_id,
                "MAT",
                f"MAT-{recurso}",
                f"Material {recurso}",
                "u",
                Decimal("8.35"),
            )
        for apu_num in range(5):
            lineas = [
                LineaApuEntrada(
                    f"MAT-{recurso}",
                    f"Material {recurso}",
                    "u",
                    "MAT",
                    Decimal("1"),
                    Decimal("8.35"),
                )
                for recurso in range(3)
            ]
            resultado = calcular_apu(
                f"APU-{apu_num}",
                f"Rubro {apu_num}",
                "u",
                lineas,
                Decimal("20"),
            )
            guardar_apu_en_bd(motor, resultado, base_id=base_id)

        consultas: list[str] = []

        def _contar(_conn, _cursor, statement, _params, _context, _many) -> None:
            if statement.lstrip().upper().startswith("SELECT"):
                consultas.append(statement)

        event.listen(motor, "before_cursor_execute", _contar)
        try:
            resultados = listar_apus(motor, base_id)
        finally:
            event.remove(motor, "before_cursor_execute", _contar)

        assert len(resultados) == 5
        assert all(apu.num_componentes == 3 for apu in resultados)
        # Sin carga anticipada serían 1 + 5 + 15 = 21 consultas.
        assert len(consultas) <= 4
    finally:
        motor.dispose()
