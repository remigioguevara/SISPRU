"""Pruebas unitarias de la Fase 11A: Motor Normativo LOSNCP 2025-2026 y RGLOSNCP D.E. 193."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.nucleo import (
    DescuentoEntrada,
    ItemPlanillaEntrada,
    TerminoReajusteEntrada,
    calcular_fecha_base_b0,
    calcular_multa_contractual,
    calcular_planilla_normativa,
    calcular_reajuste_anticipo,
    calcular_reliquidacion_reajuste,
    evaluar_procedimiento_obra,
    evaluar_reajuste_con_mora,
    evaluar_variaciones_obra,
)


def test_fecha_base_b0_y_clasificacion_procedimiento_obra() -> None:
    """Verifica fecha base B0 (-30 días, Art. 382), Ínfima ($10k, Art. 52.1) y DT ($1M, Art. 71)."""
    assert calcular_fecha_base_b0(date(2026, 7, 31)) == date(2026, 7, 1)

    infima = evaluar_procedimiento_obra(Decimal("9850.50"))
    assert infima.procedimiento_sugerido == "INFIMA_CUANTIA"
    assert infima.requiere_desagregacion_tecnologica is False

    licitacion = evaluar_procedimiento_obra(Decimal("250000.00"))
    assert licitacion.procedimiento_sugerido == "LICITACION_OBRA"
    assert licitacion.requiere_desagregacion_tecnologica is False

    gran_obra = evaluar_procedimiento_obra(Decimal("1250000.00"))
    assert gran_obra.procedimiento_sugerido == "LICITACION_OBRA"
    assert gran_obra.requiere_desagregacion_tecnologica is True

    privada = evaluar_procedimiento_obra(Decimal("2000000.00"), es_obra_publica=False)
    assert privada.procedimiento_sugerido == "OBRA_PRIVADA"
    assert privada.requiere_desagregacion_tecnologica is False


def test_planilla_normativa_p0_neto_de_anticipo_y_renuncia() -> None:
    """RGLOSNCP Arts. 382/388/389: P0 descuenta anticipo antes de aplicar Fr; Art. 386 renuncia."""
    items = [
        ItemPlanillaEntrada("RUB-01", "Hormigón f'c=210", Decimal("100"), Decimal("100.00")),
    ]
    # Subtotal = 10 000, Anticipo 30 % = 3 000 -> P0 neto = 7 000
    # Con Fr = 1.10 -> Pr = 7 700, Reajuste = 700, Multa = 200 -> Líquido = 7 500
    res = calcular_planilla_normativa(
        items=items,
        porcentaje_anticipo=Decimal("30"),
        factor_reajuste=Decimal("1.10"),
        estado_reajuste="PROVISIONAL",
        otros_descuentos=[DescuentoEntrada("Multa retraso", monto_fijo=Decimal("200.00"))],
    )
    assert res.subtotal_ejecutado == Decimal("10000.00")
    assert res.amortizacion_anticipo == Decimal("3000.00")
    assert res.valor_base_p0 == Decimal("7000.00")
    assert res.valor_reajustado_pr == Decimal("7700.00")
    assert res.valor_reajuste == Decimal("700.00")
    assert res.liquido_a_pagar == Decimal("7500.00")
    assert res.estado_reajuste == "PROVISIONAL"

    # Renuncia expresa al reajuste (RGLOSNCP Art. 386)
    res_ren = calcular_planilla_normativa(
        items=items,
        porcentaje_anticipo=Decimal("30"),
        factor_reajuste=Decimal("1.10"),
        renuncia_reajuste=True,
    )
    assert res_ren.valor_reajuste == Decimal("0.00")
    assert res_ren.estado_reajuste == "RENUNCIADO"
    assert res_ren.liquido_a_pagar == Decimal("7000.00")


def test_reajuste_anticipo_y_reliquidacion_provisional_a_definitiva() -> None:
    """Verifica reajuste de anticipo (Art. 389) y reliquidación definitiva INEC (Art. 386)."""
    terminos_ant = [
        TerminoReajusteEntrada("B", Decimal("0.400"), Decimal("100"), Decimal("105")),
        TerminoReajusteEntrada("C", Decimal("0.400"), Decimal("100"), Decimal("110")),
        TerminoReajusteEntrada("X", Decimal("0.200"), Decimal("100"), Decimal("100")),
    ]
    # Fr = 0.4*1.05 + 0.4*1.10 + 0.2*1.00 = 0.42 + 0.44 + 0.20 = 1.06
    reaj_ant = calcular_reajuste_anticipo(Decimal("50000.00"), terminos_ant)
    assert reaj_ant.factor_reajuste == Decimal("1.060000")
    assert reaj_ant.monto_reajuste == Decimal("3000.00")

    # Reliquidación: se pagó 500.00 provisional sobre P0=10 000; con Fr definitivo 1.06 -> 600.00
    reliq = calcular_reliquidacion_reajuste(
        reajuste_provisional_pagado=Decimal("500.00"),
        valor_base_p0=Decimal("10000.00"),
        terminos_definitivos=terminos_ant,
    )
    assert reliq.reajuste_definitivo == Decimal("600.00")
    assert reliq.diferencia_a_liquidar == Decimal("100.00")

    # Si el índice definitivo bajó respecto al provisional -> diferencia negativa a descontar
    reliq_neg = calcular_reliquidacion_reajuste(
        reajuste_provisional_pagado=Decimal("750.00"),
        valor_base_p0=Decimal("10000.00"),
        terminos_definitivos=terminos_ant,
    )
    assert reliq_neg.diferencia_a_liquidar == Decimal("-150.00")


def test_evaluar_reajuste_con_mora_cronograma() -> None:
    """RGLOSNCP Arts. 385 y 390: mora imputable usa índices del cronograma vigente."""
    terminos_cronograma = [
        TerminoReajusteEntrada("B", Decimal("0.500"), Decimal("100"), Decimal("104")),
        TerminoReajusteEntrada("X", Decimal("0.500"), Decimal("100"), Decimal("104")),
    ]  # Fr = 1.04
    terminos_mes_pago = [
        TerminoReajusteEntrada("B", Decimal("0.500"), Decimal("100"), Decimal("112")),
        TerminoReajusteEntrada("X", Decimal("0.500"), Decimal("100"), Decimal("112")),
    ]  # Fr = 1.12

    mora_contratista = evaluar_reajuste_con_mora(
        valor_programado_periodo=Decimal("20000.00"),
        valor_ejecutado_periodo=Decimal("12000.00"),
        valor_base_p0=Decimal("10000.00"),
        terminos_periodo_programado=terminos_cronograma,
        terminos_periodo_ejecucion=terminos_mes_pago,
        causa_retraso="IMPUTABLE_CONTRATISTA",
    )
    assert mora_contratista.brecha_cumplimiento == Decimal("-8000.00")
    assert mora_contratista.reajuste.factor_reajuste == Decimal("1.040000")
    assert mora_contratista.reajuste.monto_reajuste == Decimal("400.00")

    no_imputable = evaluar_reajuste_con_mora(
        valor_programado_periodo=Decimal("20000.00"),
        valor_ejecutado_periodo=Decimal("12000.00"),
        valor_base_p0=Decimal("10000.00"),
        terminos_periodo_programado=terminos_cronograma,
        terminos_periodo_ejecucion=terminos_mes_pago,
        causa_retraso="NO_IMPUTABLE_CONTRATISTA",
    )
    assert no_imputable.reajuste.factor_reajuste == Decimal("1.120000")
    assert no_imputable.reajuste.monto_reajuste == Decimal("1200.00")


def test_multa_contractual_y_topes_variaciones_obra() -> None:
    """Verifica multa 1 x 1.000 (Art. 375) y topes 5 % / 2 % / 8 % / 15 % / 35 % (Arts. 87-89)."""
    multa = calcular_multa_contractual(Decimal("25000.00"), dias_retraso=6)
    assert multa.monto_multa == Decimal("150.00")

    with pytest.raises(ValueError):
        calcular_multa_contractual(Decimal("1000.00"), dias_retraso=-1)

    # Dentro de todos los topes ordinarios: 5 % + 2 % + 8 % = 15 % exacto
    ok = evaluar_variaciones_obra(
        monto_contrato_principal=Decimal("100000.00"),
        monto_diferencia_cantidades=Decimal("5000.00"),
        monto_ordenes_trabajo=Decimal("2000.00"),
        monto_contratos_complementarios=Decimal("8000.00"),
    )
    assert ok.cumple_topes_ordinarios is True
    assert ok.requiere_informe_previo_cge is False
    assert ok.excede_tope_absoluto is False
    assert ok.pct_total_variaciones == Decimal("15.00")
    assert ok.alertas == []

    # Supera 15 % (requiere CGE) y diferencia de cantidades > 5 %
    cge = evaluar_variaciones_obra(
        monto_contrato_principal=Decimal("100000.00"),
        monto_diferencia_cantidades=Decimal("6000.00"),
        monto_ordenes_trabajo=Decimal("2000.00"),
        monto_contratos_complementarios=Decimal("10000.00"),
    )
    assert cge.cumple_topes_ordinarios is False
    assert cge.requiere_informe_previo_cge is True
    assert cge.excede_tope_absoluto is False
    assert len(cge.alertas) == 3

    # Supera tope absoluto 35 %
    absoluto = evaluar_variaciones_obra(
        monto_contrato_principal=Decimal("100000.00"),
        monto_contratos_complementarios=Decimal("36000.00"),
    )
    assert absoluto.excede_tope_absoluto is True
    assert absoluto.requiere_informe_previo_cge is True
