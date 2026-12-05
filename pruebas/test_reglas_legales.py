"""Pruebas de las reglas legales del reajuste y las variaciones de obra.

Cubren dos correcciones del análisis del 2026-12-05:

1. El residuo de redondeo no puede producir un coeficiente negativo.
2. Los topes legales se deciden con el porcentaje exacto, no con el redondeado.
"""

from __future__ import annotations

from decimal import Decimal

from src.nucleo.reajuste import (
    TerminoFormulaEntrada,
    calcular_coeficientes_polinomica,
    evaluar_variaciones_obra,
)


def test_coeficiente_no_queda_negativo_al_absorber_el_residuo() -> None:
    """El término de ajuste diminuto no debe recibir un residuo que lo haga negativo."""
    terminos = [
        TerminoFormulaEntrada(termino=clave, descripcion=clave, costo_directo=Decimal("100"))
        for clave in "BCDEFG"
    ]
    terminos.append(
        TerminoFormulaEntrada(termino="X", descripcion="Ajuste", costo_directo=Decimal("0.0001"))
    )

    resultado = calcular_coeficientes_polinomica(terminos, decimales=3, termino_ajuste="X")

    assert all(termino.coeficiente >= Decimal("0") for termino in resultado.terminos)
    assert all(termino.coeficiente <= Decimal("1") for termino in resultado.terminos)
    assert resultado.suma_coeficientes == Decimal("1.000")


def test_variacion_mayor_al_15_por_ciento_exige_informe_cge() -> None:
    """15.004 % se muestra como 15.00 %, pero debe superar el tope ordinario."""
    resultado = evaluar_variaciones_obra(
        Decimal("100000.00"),
        monto_diferencia_cantidades=Decimal("15004.00"),
    )

    assert resultado.pct_total_variaciones == Decimal("15.00")
    assert resultado.requiere_informe_previo_cge is True


def test_variacion_exactamente_en_el_tope_no_exige_informe_cge() -> None:
    """Estar justo en el 15 % no dispara el informe previo de la CGE."""
    resultado = evaluar_variaciones_obra(
        Decimal("100000.00"),
        monto_diferencia_cantidades=Decimal("15000.00"),
    )

    assert resultado.pct_total_variaciones == Decimal("15.00")
    assert resultado.requiere_informe_previo_cge is False
    assert resultado.excede_tope_absoluto is False
