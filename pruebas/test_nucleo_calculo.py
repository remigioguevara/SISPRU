"""Suite de pruebas unitarias para el motor de cálculo puro (src/nucleo/)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

import pytest

from src.nucleo import (
    ActividadEntrada,
    CalendarioLaboral,
    CapituloEntrada,
    DescuentoEntrada,
    EnlaceEntrada,
    ItemPlanillaEntrada,
    ItemPresupuestoEntrada,
    LineaApuEntrada,
    PartidaAuxiliar,
    TerminoFormulaEntrada,
    TerminoReajusteEntrada,
    calcular_apu,
    calcular_auxiliar_equipo,
    calcular_auxiliar_mano_obra,
    calcular_auxiliar_transporte,
    calcular_coeficientes_polinomica,
    calcular_cronograma_valorado,
    calcular_desglose_recursos,
    calcular_planilla,
    calcular_presupuesto,
    calcular_reajuste_precios,
    programar_actividades,
)


def test_cuadros_auxiliares_equipo_mo_transporte() -> None:
    """Valida los tres cuadros auxiliares (Equipo, Mano de Obra y Transporte)."""
    costo_eq = calcular_auxiliar_equipo(
        [
            PartidaAuxiliar("Depreciación", Decimal("12.50")),
            PartidaAuxiliar("Combustible y lubricantes", Decimal("18.75")),
            PartidaAuxiliar("Mantenimiento", Decimal("6.25")),
        ]
    )
    assert costo_eq == Decimal("37.5000")

    mo = calcular_auxiliar_mano_obra(
        salario_ley=Decimal("460.00"),
        adicionales=[
            PartidaAuxiliar("Aporte Patronal IESS", Decimal("55.89")),
            PartidaAuxiliar("Décimos y Vacaciones", Decimal("95.11")),
        ],
        transporte=Decimal("29.00"),
        horas_laborables=Decimal("160"),
    )
    assert mo.costo_mensual_total == Decimal("640.0000")
    assert mo.salario_real_hora == Decimal("4.0000")

    tr = calcular_auxiliar_transporte(
        tarifa_horaria_equipo=Decimal("30.00"),
        capacidad=Decimal("8.0"),
        tiempo_util_min=Decimal("50"),
        velocidad_km_h=Decimal("30"),
        distancia_km=Decimal("5"),
        tiempo_fijo_min=Decimal("5"),
        factor_compactacion=Decimal("1.0"),
    )
    # tiempo_viaje = 2*5/30*60 = 20 min; ciclo = 25 min; ciclos/h = 50/25 = 2; R = 16 m3/h
    assert tr.tiempo_ciclo_min == Decimal("25.0000")
    assert tr.ciclos_por_hora == Decimal("2.0000")
    assert tr.rendimiento_horario == Decimal("16.0000")
    assert tr.costo_unitario_transporte == Decimal("1.8750")


def test_calculo_apu_completo_con_indirectos() -> None:
    """Valida cálculo de APU con modos DIRECTO, FACTOR y HORARIO más 20% indirectos."""
    apu = calcular_apu(
        codigo="HOR-210",
        descripcion="Hormigón simple f'c=210 kg/cm2",
        unidad="m3",
        componentes=[
            LineaApuEntrada("EQ-01", "Concretera 1 saco", "h", "EQ", Decimal("1"), Decimal("6.00"), Decimal("0.5"), "FACTOR"),
            LineaApuEntrada("MO-01", "Albañil", "h", "MO", Decimal("2"), Decimal("4.50"), Decimal("2.0"), "HORARIO"),
            LineaApuEntrada("MAT-01", "Cemento Portland", "saco", "MAT", Decimal("7.0"), Decimal("8.50"), Decimal("1"), "DIRECTO"),
            LineaApuEntrada("TR-01", "Transporte áridos", "m3-km", "TR", Decimal("5.0"), Decimal("0.60"), Decimal("1"), "DIRECTO"),
        ],
        porcentaje_indirectos=Decimal("20"),
    )
    # EQ: 1 * 0.5 * 6.00 = 3.00
    # MO: (2 / 2.0) * 4.50 = 4.50
    # MAT: 7.0 * 8.50 = 59.50
    # TR: 5.0 * 0.60 = 3.00
    # CD = 70.00; CI (20%) = 14.00; PU = 84.00
    assert apu.subtotal_equipo == Decimal("3.0000")
    assert apu.subtotal_mano_obra == Decimal("4.5000")
    assert apu.subtotal_materiales == Decimal("59.5000")
    assert apu.subtotal_transporte == Decimal("3.0000")
    assert apu.costo_directo == Decimal("70.0000")
    assert apu.costo_indirecto == Decimal("14.0000")
    assert apu.precio_unitario == Decimal("84.00")


def test_presupuesto_jerarquico_y_desglose_recursos() -> None:
    """Valida presupuesto recursivo con subcapítulos, indirectos, IVA y explosión de recursos."""
    apu_hor = calcular_apu(
        codigo="HOR-210",
        descripcion="Hormigón 210",
        unidad="m3",
        componentes=[
            LineaApuEntrada("MAT-CEM", "Cemento", "saco", "MAT", Decimal("7"), Decimal("8.00")),
            LineaApuEntrada("MO-ALB", "Albañil", "h", "MO", Decimal("2"), Decimal("5.00")),
        ],
    )
    apu_ace = calcular_apu(
        codigo="ACE-4200",
        descripcion="Acero de refuerzo",
        unidad="kg",
        componentes=[
            LineaApuEntrada("MAT-ACE", "Acero corrugado", "kg", "MAT", Decimal("1.05"), Decimal("1.20")),
            LineaApuEntrada("MO-ALB", "Albañil", "h", "MO", Decimal("0.10"), Decimal("5.00")),
        ],
    )

    capitulos = [
        CapituloEntrada(
            codigo="01",
            descripcion="ESTRUCTURA",
            subcapitulos=[
                CapituloEntrada(
                    codigo="01.01",
                    descripcion="CIMENTACIÓN",
                    items=[
                        ItemPresupuestoEntrada("HOR-210", "1.1.1", "Hormigón", "m3", Decimal("10"), apu_hor.costo_directo, apu_hor),
                        ItemPresupuestoEntrada("ACE-4200", "1.1.2", "Acero", "kg", Decimal("1000"), apu_ace.costo_directo, apu_ace),
                    ],
                )
            ],
        )
    ]

    res = calcular_presupuesto(
        capitulos, porcentaje_indirectos=Decimal("20"), porcentaje_iva=Decimal("15")
    )
    # HOR: CD=66 -> PU=79.20 * 10 = 792.00 (CD=660)
    # ACE: CD=1.76 -> PU=2.11 * 1000 = 2110.00 (CD=1760)
    assert res.total_directo == Decimal("2420.00")
    assert res.subtotal_obra == Decimal("2902.00")
    assert res.valor_iva == Decimal("435.30")
    assert res.total_general == Decimal("3337.30")

    recursos = calcular_desglose_recursos(capitulos)
    assert len(recursos) == 3
    # Albañil consolidado: 10*2 + 1000*0.10 = 120 h * 5.00 = 600.00
    albanil = next(r for r in recursos if r.codigo_recurso == "MO-ALB")
    assert albanil.cantidad_total == Decimal("120.0000")
    assert albanil.costo_total == Decimal("600.00")
    assert sum((r.costo_total for r in recursos), Decimal("0")) == Decimal("2420.00")


def test_cronograma_precedencias_y_curva_s() -> None:
    """Valida calendario laboral con feriados, enlaces FS/SS, ciclos y cuadre al 100% de Curva S."""
    calendario = CalendarioLaboral(feriados=frozenset({date(2026, 5, 1)}))
    actividades = [
        ActividadEntrada("A1", "Replanteo", duracion_dias=5, costo_total=Decimal("1000.00")),
        ActividadEntrada("A2", "Excavación", duracion_dias=10, costo_total=Decimal("3000.00")),
        ActividadEntrada("A3", "Hormigonado", duracion_dias=15, costo_total=Decimal("6000.00")),
    ]
    enlaces = [
        EnlaceEntrada("A1", "A2", tipo="FS", posposicion_dias=0),
        EnlaceEntrada("A2", "A3", tipo="SS", posposicion_dias=5),
    ]

    res = calcular_cronograma_valorado(
        fecha_inicio_proyecto=date(2026, 4, 27),  # lunes
        actividades=actividades,
        enlaces=enlaces,
        calendario=calendario,
    )
    # A1 empieza lun 27 abr, 5 días hábiles saltando feriado 1 may -> termina lun 4 may
    assert res.actividades[0].fecha_inicio == date(2026, 4, 27)
    assert res.actividades[0].fecha_fin == date(2026, 5, 4)
    # A2 empieza mar 5 may
    assert res.actividades[1].fecha_inicio == date(2026, 5, 5)
    # Cuadre exacto al centavo y al 100 % en el último período
    assert res.monto_total_programado == Decimal("10000.00")
    assert res.periodos[-1].monto_acumulado == Decimal("10000.00")
    assert res.periodos[-1].porcentaje_acumulado == Decimal("100.0000")

    # Detección de ciclos
    with pytest.raises(ValueError, match="circular"):
        programar_actividades(
            date(2026, 5, 1),
            actividades[:2],
            [EnlaceEntrada("A1", "A2", "FS"), EnlaceEntrada("A2", "A1", "FS")],
        )


def test_formula_polinomica_reajuste_y_planilla() -> None:
    """Valida suma exacta de coeficientes = 1.000, cálculo Pr y liquidación de planilla."""
    formula = calcular_coeficientes_polinomica(
        [
            TerminoFormulaEntrada("B", "Mano de Obra", Decimal("10000")),
            TerminoFormulaEntrada("C", "Cemento", Decimal("10000")),
            TerminoFormulaEntrada("X", "Varios", Decimal("10000")),
        ],
        decimales=3,
        termino_ajuste="X",
    )
    # 1/3 = 0.333 cada uno -> residuo 0.001 absorbido en X (0.334)
    assert formula.suma_coeficientes == Decimal("1.000")
    coef_x = next(t.coeficiente for t in formula.terminos if t.termino == "X")
    assert coef_x == Decimal("0.334")

    reajuste = calcular_reajuste_precios(
        valor_planilla_base=Decimal("50000.00"),
        terminos=[
            TerminoReajusteEntrada("B", Decimal("0.333"), Decimal("100"), Decimal("110")),
            TerminoReajusteEntrada("C", Decimal("0.333"), Decimal("200"), Decimal("220")),
            TerminoReajusteEntrada("X", Decimal("0.334"), Decimal("150"), Decimal("165")),
        ],
    )
    # Todos los índices suben 10 % -> Fr = 1.100000, Pr = 55000.00, Reajuste = 5000.00
    assert reajuste.factor_reajuste == Decimal("1.100000")
    assert reajuste.valor_reajustado == Decimal("55000.00")
    assert reajuste.monto_reajuste == Decimal("5000.00")

    planilla = calcular_planilla(
        items=[
            ItemPlanillaEntrada("HOR-210", "Hormigón", Decimal("500"), Decimal("100.00")),
        ],
        valor_reajuste=reajuste.monto_reajuste,
        descuentos=[
            DescuentoEntrada("Amortización Anticipo 30%", porcentaje=Decimal("30")),
            DescuentoEntrada("Multa retraso", monto_fijo=Decimal("250.00")),
        ],
    )
    # Subtotal = 50000, Reajuste = 5000, Total bruto = 55000, Desc = 15250, Líquido = 39750
    assert planilla.subtotal_ejecutado == Decimal("50000.00")
    assert planilla.total_descuentos == Decimal("15250.00")
    assert planilla.liquido_a_pagar == Decimal("39750.00")
