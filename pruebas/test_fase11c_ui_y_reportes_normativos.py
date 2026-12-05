"""Pruebas de la Fase 11C: UI normativa LOSNCP (Proyectos, Planillas P0 Neto, Multas, Variaciones, IPCO) y Reportes."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
from PySide6.QtCore import QDate

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada, calcular_presupuesto
from src.reportes import exportar_presupuesto_excel, generar_pdf_presupuesto


def test_fase11c_ui_normativa_proyectos_reajuste_e_indices(qtbot, tmp_path: Path) -> None:
    """Valida campos LOSNCP en Proyectos, P0 neto/multa/variaciones en Reajuste y botón IPCO."""
    motor = inicializar_base_datos(tmp_path / "ui_fase11c.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        # 1. Pestaña Proyectos: campos LOSNCP y fecha base B0 (-30 días)
        mp = ventana.mod_proyectos
        mp.entrada_cpc.setText("532110011")
        mp.combo_procedimiento.setCurrentText("LICITACION_OBRA")
        mp.fecha_cierre.setDate(QDate(2026, 7, 31))
        assert "2026-07-01" in mp.lbl_fecha_b0.text()
        mp.spin_vae.setValue(45.0)
        mp.chk_renuncia_reajuste.setChecked(True)
        assert mp.guardar_actual() is not None

        # 2. Pestaña Fórmula Polinómica y Planillas: P0 Neto, Renuncia, Multas Art. 375 y Topes
        mr = ventana.mod_reajuste
        plan_prov = mr.recalcular_planilla()
        assert plan_prov.valor_base_p0 < plan_prov.subtotal_ejecutado
        assert "P0 Neto:" in mr.lbl_resumen_planilla.text()

        mr.combo_estado_reajuste.setCurrentText("RENUNCIADO")
        plan_ren = mr.recalcular_planilla()
        assert plan_ren.valor_reajuste == Decimal("0.00")

        # Calculadora de multa 1 x 1.000 (Art. 375): 25 000 * 0.001 * 4 = 100.00 USD
        mr.spin_obligacion.setValue(25000.0)
        mr.spin_dias_retraso.setValue(4)
        multa = mr.calcular_y_aplicar_multa()
        assert multa.monto_multa == Decimal("100.00")
        assert abs(mr.spin_multa.value() - 100.0) < 0.01

        # Validador de variaciones: 6 % diferencia cantidades + 10 % complementarios -> alerta
        mr.spin_contrato_principal.setValue(100000.0)
        mr.spin_dif_cantidades.setValue(6000.0)
        mr.spin_complementarios.setValue(10000.0)
        var = mr.validar_variaciones_obra()
        assert var.cumple_topes_ordinarios is False
        assert var.requiere_informe_previo_cge is True
        assert "ALERTA NORMATIVA" in mr.lbl_resultado_variaciones.text()

        # 3. Pestaña Índices INEC: botón IPCO (.xlsx/.csv)
        assert "IPCO" in ventana.mod_indices.btn_importar_ipco.text()
    finally:
        motor.dispose()


def test_fase11c_reportes_con_metadatos_normativos(tmp_path: Path) -> None:
    """Verifica inclusión de CPC y Fecha Base B0 en reportes Excel y PDF de Presupuesto."""
    pres = calcular_presupuesto(
        [
            CapituloEntrada(
                "01",
                "ESTRUCTURA",
                [
                    ItemPresupuestoEntrada(
                        codigo="HOR-210",
                        item="1.1",
                        descripcion="Hormigón",
                        unidad="m3",
                        cantidad=Decimal("10"),
                        costo_directo_unitario=Decimal("100"),
                    )
                ],
            )
        ],
        porcentaje_indirectos=Decimal("20"),
        porcentaje_iva=Decimal("15"),
    )

    ruta_xlsx = exportar_presupuesto_excel(
        pres,
        "Puente Río Yanuncay",
        tmp_path / "pres_normativo.xlsx",
        codigo_cpc="532110011",
        fecha_base_b0="2026-07-01",
    )
    wb = load_workbook(ruta_xlsx)
    assert "TABLA DE DESCRIPCIÓN DE RUBROS" in wb["Presupuesto"]["A1"].value
    assert "532110011" in wb["Presupuesto"]["A2"].value
    assert "2026-07-01" in wb["Presupuesto"]["A2"].value

    ruta_pdf = generar_pdf_presupuesto(
        pres,
        "Puente Río Yanuncay",
        tmp_path / "pres_normativo.pdf",
        codigo_cpc="532110011",
        fecha_base_b0="2026-07-01",
    )
    assert ruta_pdf.exists() and ruta_pdf.stat().st_size > 1000
