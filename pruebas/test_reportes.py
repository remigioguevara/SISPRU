"""Pruebas automatizadas para exportadores Excel (openpyxl) y PDF (ReportLab)."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

from src.nucleo import (
    ActividadEntrada,
    CapituloEntrada,
    EnlaceEntrada,
    ItemPresupuestoEntrada,
    LineaApuEntrada,
    TerminoFormulaEntrada,
    TerminoReajusteEntrada,
    calcular_apu,
    calcular_coeficientes_polinomica,
    calcular_cronograma_valorado,
    calcular_desglose_recursos,
    calcular_presupuesto,
    calcular_reajuste_precios,
)
from src.reportes import (
    exportar_apu_excel,
    exportar_cronograma_excel,
    exportar_presupuesto_excel,
    exportar_reajuste_excel,
    generar_pdf_apu,
    generar_pdf_cronograma,
    generar_pdf_presupuesto,
)


def test_exportar_apu_excel_y_pdf(tmp_path: Path) -> None:
    """Verifica creación válida de APU en .xlsx y .pdf."""
    apu = calcular_apu(
        "HOR-210",
        "Hormigón simple f'c=210 kg/cm2",
        "m3",
        [
            LineaApuEntrada("EQ-01", "Concretera", "h", "EQ", Decimal("1"), Decimal("6.00"), Decimal("0.5"), "FACTOR"),
            LineaApuEntrada("MAT-01", "Cemento", "saco", "MAT", Decimal("7"), Decimal("8.50")),
        ],
        porcentaje_indirectos=Decimal("20"),
    )

    ruta_xlsx = exportar_apu_excel(apu, tmp_path / "apu.xlsx")
    wb = load_workbook(ruta_xlsx)
    assert "APU" in wb.sheetnames
    assert wb["APU"]["A1"].value == "SISPRU — ANÁLISIS DE PRECIO UNITARIO (APU)"
    wb.close()

    ruta_pdf = generar_pdf_apu(apu, tmp_path / "apu.pdf")
    datos_pdf = ruta_pdf.read_bytes()
    assert datos_pdf.startswith(b"%PDF-")
    assert len(datos_pdf) > 1500


def test_exportar_presupuesto_cronograma_y_reajuste(tmp_path: Path) -> None:
    """Verifica exportación Excel y PDF de Presupuesto, Cronograma (Curva S) y Fórmula Polinómica."""
    apu = calcular_apu(
        "HOR-210",
        "Hormigón 210",
        "m3",
        [LineaApuEntrada("MAT-CEM", "Cemento", "saco", "MAT", Decimal("7"), Decimal("8.00"))],
    )
    caps = [
        CapituloEntrada(
            "01",
            "ESTRUCTURA",
            items=[
                ItemPresupuestoEntrada("HOR-210", "1.1", "Hormigón", "m3", Decimal("10"), apu.costo_directo, apu)
            ],
        )
    ]
    pres = calcular_presupuesto(caps, Decimal("20"), Decimal("15"))
    recs = calcular_desglose_recursos(caps)

    xlsx_pres = exportar_presupuesto_excel(pres, "Edificio Prueba", tmp_path / "presupuesto.xlsx", recs)
    wb_p = load_workbook(xlsx_pres)
    assert set(wb_p.sheetnames) == {"Presupuesto", "Desglose_Recursos"}
    wb_p.close()

    pdf_pres = generar_pdf_presupuesto(pres, "Edificio Prueba", tmp_path / "presupuesto.pdf")
    assert pdf_pres.read_bytes().startswith(b"%PDF-")

    cron = calcular_cronograma_valorado(
        date(2026, 5, 4),
        [
            ActividadEntrada("A1", "Replanteo", 10, Decimal("5000.00")),
            ActividadEntrada("A2", "Estructura", 25, Decimal("25000.00")),
        ],
        [EnlaceEntrada("A1", "A2", "FS")],
    )
    xlsx_cron = exportar_cronograma_excel(cron, "Edificio Prueba", tmp_path / "cronograma.xlsx")
    wb_c = load_workbook(xlsx_cron)
    assert set(wb_c.sheetnames) == {"Actividades", "Cronograma_Valorado"}
    wb_c.close()

    pdf_cron = generar_pdf_cronograma(cron, "Edificio Prueba", tmp_path / "cronograma_curva_s.pdf")
    datos_cron_pdf = pdf_cron.read_bytes()
    assert datos_cron_pdf.startswith(b"%PDF-")
    assert len(datos_cron_pdf) > 10000  # Incluye imagen PNG de la Curva S

    formula = calcular_coeficientes_polinomica(
        [
            TerminoFormulaEntrada("B", "Mano de Obra", Decimal("60000")),
            TerminoFormulaEntrada("X", "Varios", Decimal("40000")),
        ]
    )
    reajuste = calcular_reajuste_precios(
        Decimal("20000.00"),
        [
            TerminoReajusteEntrada("B", Decimal("0.600"), Decimal("100"), Decimal("110")),
            TerminoReajusteEntrada("X", Decimal("0.400"), Decimal("100"), Decimal("105")),
        ],
    )
    xlsx_reaj = exportar_reajuste_excel(formula, reajuste, "Edificio Prueba", tmp_path / "reajuste.xlsx")
    wb_r = load_workbook(xlsx_reaj)
    assert "Formula_Polinomica" in wb_r.sheetnames
    wb_r.close()
