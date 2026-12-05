"""Pruebas de la Fase 10: Cuadrilla Tipo, Fórmula desde Presupuesto, Planillas y Editor INEC."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import crear_indice_precio
from src.nucleo import CategoriaCuadrillaEntrada, calcular_cuadrilla_tipo


def test_cuadrilla_tipo_suma_exacta() -> None:
    """Valida que la Cuadrilla Tipo garantice suma exacta de coeficientes = 1.000."""
    res = calcular_cuadrilla_tipo(
        [
            CategoriaCuadrillaEntrada("Maestro Mayor", Decimal("10000")),
            CategoriaCuadrillaEntrada("Albañil", Decimal("10000")),
            CategoriaCuadrillaEntrada("Peón", Decimal("10000")),
        ]
    )
    assert res.suma_coeficientes == Decimal("1.000")
    assert res.costo_directo_total_mo == Decimal("30000")


def test_flujo_completo_fase10_reajuste_planilla_e_indices_ui(qtbot, tmp_path: Path) -> None:
    """Valida generación de Fórmula desde Presupuesto, Cuadrilla, Planilla y editor mensual INEC."""
    motor = inicializar_base_datos(tmp_path / "ui_fase10.sqlite")
    try:
        crear_indice_precio(motor, "IND-CEM", "Cemento Portland Tipo I")
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        # 1. Guardar APU para habilitar desglose en Presupuesto y generar Fórmula Polinómica
        ventana.aceptar_datos_de_ejemplo()
        ventana.guardar_todo_en_bd()
        ventana.mod_presupuesto.recalcular()
        assert ventana.mod_reajuste.generar_desde_presupuesto() is True
        assert ventana.mod_reajuste.ultima_formula is not None
        assert ventana.mod_reajuste.ultima_formula.suma_coeficientes == Decimal("1.000")

        # 2. Cuadrilla Tipo suma exacta = 1.000
        cuad = ventana.mod_reajuste.recalcular_cuadrilla()
        assert cuad.suma_coeficientes == Decimal("1.000")

        # 3. Liquidación de Planilla con reajuste automático y anticipo 30 %
        plan = ventana.mod_reajuste.recalcular_planilla()
        assert plan.subtotal_ejecutado > Decimal("0")
        assert plan.valor_reajuste > Decimal("0")
        assert plan.liquido_a_pagar > Decimal("0")

        # 4. Editor manual mensual de índices INEC
        ventana.mod_indices.cargar_catalogo()
        assert ventana.mod_indices.tabla_catalogo.rowCount() == 1
        ventana.mod_indices.tabla_catalogo.selectRow(0)
        ventana.mod_indices.spin_anio.setValue(2026)
        ventana.mod_indices.spin_mes.setValue(6)
        ventana.mod_indices.spin_valor.setValue(148.75)
        assert ventana.mod_indices.guardar_valor_mensual_actual() is True
        assert ventana.mod_indices.tabla_serie.rowCount() == 1
        assert ventana.mod_indices.tabla_serie.item(0, 2).text() == "148.7500"
    finally:
        motor.dispose()
