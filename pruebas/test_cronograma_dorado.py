"""Pruebas doradas del cronograma y de la ruta crítica (fase F5).

Las pruebas doradas congelan el comportamiento actual del motor: fechas,
duraciones, montos por período y totales. Cualquier cambio no buscado en el
cálculo hace fallar estas pruebas.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.nucleo.cronograma import (
    ActividadEntrada,
    CalendarioLaboral,
    EnlaceEntrada,
    calcular_cronograma_valorado,
    calcular_uso_recursos_por_periodo,
)


def _actividad(codigo: str, duracion: int, costo: str, fija: date | None = None):
    return ActividadEntrada(codigo, codigo, duracion, Decimal(costo), fija)


# (nombre, actividades, enlaces, calendario, fecha_inicio, esperado)
ESCENARIOS = [
    (
        "cadena FS",
        [_actividad("A", 5, "1000"), _actividad("B", 10, "2000")],
        [EnlaceEntrada("A", "B")],
        None,
        date(2026, 1, 5),
        {
            "inicio": date(2026, 1, 5),
            "fin": date(2026, 1, 23),
            "duracion": 15,
            "fechas": {
                "A": (date(2026, 1, 5), date(2026, 1, 9)),
                "B": (date(2026, 1, 12), date(2026, 1, 23)),
            },
            "periodos": [("2026-01", "3000.00", "100.0000")],
            "total": "3000.00",
        },
    ),
    (
        "feriado intermedio",
        [_actividad("A", 5, "1000"), _actividad("B", 10, "2000")],
        [EnlaceEntrada("A", "B")],
        CalendarioLaboral(feriados=frozenset({date(2026, 1, 12)})),
        date(2026, 1, 5),
        {
            "inicio": date(2026, 1, 5),
            "fin": date(2026, 1, 26),
            "duracion": 15,
            "fechas": {
                "A": (date(2026, 1, 5), date(2026, 1, 9)),
                "B": (date(2026, 1, 13), date(2026, 1, 26)),
            },
            "periodos": [("2026-01", "3000.00", "100.0000")],
            "total": "3000.00",
        },
    ),
    (
        "enlace SS con posposición",
        [_actividad("A", 10, "1000"), _actividad("B", 5, "500")],
        [EnlaceEntrada("A", "B", tipo="SS", posposicion_dias=2)],
        None,
        date(2026, 1, 5),
        {
            "inicio": date(2026, 1, 5),
            "fin": date(2026, 1, 16),
            "duracion": 10,
            "fechas": {
                "A": (date(2026, 1, 5), date(2026, 1, 16)),
                "B": (date(2026, 1, 7), date(2026, 1, 13)),
            },
            "periodos": [("2026-01", "1500.00", "100.0000")],
            "total": "1500.00",
        },
    ),
    (
        "enlace FF con posposición",
        [_actividad("A", 10, "1000"), _actividad("B", 4, "500")],
        [EnlaceEntrada("A", "B", tipo="FF", posposicion_dias=1)],
        None,
        date(2026, 1, 5),
        {
            "inicio": date(2026, 1, 5),
            "fin": date(2026, 1, 19),
            "duracion": 11,
            "fechas": {
                "A": (date(2026, 1, 5), date(2026, 1, 16)),
                "B": (date(2026, 1, 14), date(2026, 1, 19)),
            },
            "periodos": [("2026-01", "1500.00", "100.0000")],
            "total": "1500.00",
        },
    ),
    (
        "varios meses",
        [_actividad("A", 20, "3000"), _actividad("B", 15, "1500")],
        [EnlaceEntrada("A", "B")],
        None,
        date(2026, 1, 20),
        {
            "inicio": date(2026, 1, 20),
            "fin": date(2026, 3, 9),
            "duracion": 35,
            "fechas": {
                "A": (date(2026, 1, 20), date(2026, 2, 16)),
                "B": (date(2026, 2, 17), date(2026, 3, 9)),
            },
            "periodos": [
                ("2026-01", "1350.00", "30.0000"),
                ("2026-02", "2550.00", "86.6667"),
                ("2026-03", "600.00", "100.0000"),
            ],
            "total": "4500.00",
        },
    ),
]


@pytest.mark.parametrize(
    ("nombre", "actividades", "enlaces", "calendario", "fecha_inicio", "esperado"),
    ESCENARIOS,
    ids=[escenario[0] for escenario in ESCENARIOS],
)
def test_comportamiento_dorado_del_cronograma(
    nombre, actividades, enlaces, calendario, fecha_inicio, esperado
) -> None:
    """La programación y el valorado deben mantenerse idénticos a los congelados."""
    resultado = calcular_cronograma_valorado(
        fecha_inicio, actividades, enlaces, calendario
    )

    assert resultado.fecha_inicio_proyecto == esperado["inicio"]
    assert resultado.fecha_fin_proyecto == esperado["fin"]
    assert resultado.duracion_total_laborable == esperado["duracion"]
    assert resultado.monto_total_programado == Decimal(esperado["total"])

    for actividad in resultado.actividades:
        inicio, fin = esperado["fechas"][actividad.codigo]
        assert actividad.fecha_inicio == inicio
        assert actividad.fecha_fin == fin

    obtenidos = [
        (p.etiqueta, f"{p.monto_parcial:.2f}", f"{p.porcentaje_acumulado:.4f}")
        for p in resultado.periodos
    ]
    assert obtenidos == esperado["periodos"]


def test_ruta_critica_en_cadena_fs() -> None:
    """En una cadena FS todas las actividades son críticas y sin holgura."""
    resultado = calcular_cronograma_valorado(
        date(2026, 1, 5),
        [_actividad("A", 5, "1000"), _actividad("B", 10, "2000")],
        [EnlaceEntrada("A", "B")],
    )
    assert resultado.ruta_critica == ["A", "B"]
    assert all(actividad.es_critica for actividad in resultado.actividades)
    assert all(actividad.holgura_dias == 0 for actividad in resultado.actividades)


def test_holgura_de_actividad_no_critica() -> None:
    """La actividad corta y sin sucesoras tiene holgura respecto al fin del proyecto."""
    resultado = calcular_cronograma_valorado(
        date(2026, 1, 5),
        [_actividad("LARGA", 10, "1000"), _actividad("CORTA", 5, "500")],
        [],
    )
    holguras = {a.codigo: a.holgura_dias for a in resultado.actividades}
    assert holguras["LARGA"] == 0
    assert holguras["CORTA"] == 5
    assert resultado.ruta_critica == ["LARGA"]


def test_ruta_critica_respeta_posposicion() -> None:
    """La posposición del enlace no altera qué actividades son críticas."""
    resultado = calcular_cronograma_valorado(
        date(2026, 1, 5),
        [_actividad("A", 5, "1000"), _actividad("B", 5, "500")],
        [EnlaceEntrada("A", "B", tipo="FS", posposicion_dias=2)],
    )
    assert resultado.ruta_critica == ["A", "B"]
    assert resultado.actividades[1].fecha_inicio == date(2026, 1, 14)


def test_uso_de_recursos_cuadra_por_periodo() -> None:
    """La suma de cantidades y costos por período debe igualar el total exacto."""
    calendario = CalendarioLaboral(feriados=frozenset({date(2026, 2, 2)}))
    resultado = calcular_cronograma_valorado(
        date(2026, 1, 20),
        [_actividad("A", 20, "3000")],
        [],
        calendario,
    )
    usos = calcular_uso_recursos_por_periodo(
        resultado,
        {"A": [("MAT", "MAT-1", "Cemento", "saco", Decimal("100"), Decimal("1000"))]},
        calendario,
    )

    assert len({uso.periodo for uso in usos}) >= 2
    assert sum((uso.cantidad for uso in usos), Decimal("0")) == Decimal("100")
    assert sum((uso.costo for uso in usos), Decimal("0")) == Decimal("1000")
