"""Pruebas de precisión decimal en la persistencia (tipo ``DecimalExacto``).

Cubren la corrección del hallazgo P1 del análisis del 2026-12-05: SQLite liga
los ``Decimal`` como ``float`` y podía devolver una cifra distinta de la
guardada sin avisar.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import LIMITE_DECIMAL_EXACTO, TIPO_MONEDA
from src.datos.repositorios import guardar_proyecto
from sqlalchemy import select
from src.datos.modelos import Proyecto


def test_tipo_cuantiza_a_la_escala_declarada() -> None:
    """El valor se guarda con exactamente seis decimales."""
    assert TIPO_MONEDA.process_bind_param(Decimal("8.35"), None) == Decimal("8.350000")
    assert TIPO_MONEDA.process_result_value(7.15, None) == Decimal("7.150000")


def test_tipo_rechaza_magnitudes_no_representables() -> None:
    """Un valor que float64 no puede representar debe rechazarse, no corromperse."""
    with pytest.raises(ValueError):
        TIPO_MONEDA.process_bind_param(Decimal("123456789012.123456"), None)


def test_limite_declarado_coincide_con_la_capacidad_de_float64() -> None:
    """El límite debe quedar por debajo de 2**33 para preservar seis decimales."""
    assert LIMITE_DECIMAL_EXACTO == Decimal("8000000000")
    assert LIMITE_DECIMAL_EXACTO < Decimal(2) ** 33


def test_tipo_acepta_un_valor_justo_bajo_el_limite() -> None:
    """Un valor por debajo del límite se acepta sin alterar su escala."""
    valor = LIMITE_DECIMAL_EXACTO - Decimal("0.000001")
    assert TIPO_MONEDA.process_bind_param(valor, None) == valor


def test_porcentaje_de_indirectos_sobrevive_al_viaje_por_sqlite(tmp_path: Path) -> None:
    """Un porcentaje con seis decimales debe volver idéntico desde la base."""
    motor = inicializar_base_datos(tmp_path / "precision_decimal.sqlite")
    try:
        proyecto_id = guardar_proyecto(
            motor,
            identificador="OBRA-PRECISION",
            nombre="Proyecto de precisión",
            ubicacion="Azuay",
            contratista="Constructora de prueba",
            porcentaje_indirectos=Decimal("18.123456"),
        )
        with abrir_sesion(motor) as sesion:
            proyecto = sesion.scalar(select(Proyecto).where(Proyecto.id == proyecto_id))
            assert proyecto is not None
            assert proyecto.porcentaje_indirectos == Decimal("18.123456")
    finally:
        motor.dispose()
