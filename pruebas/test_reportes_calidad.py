"""Pruebas de calidad de los reportes (fase D1 y D2).

Comprueban que el PDF no trunca descripciones y que el Excel conserva el
``Decimal`` exacto en lugar de convertirlo a ``float``.
"""

from __future__ import annotations

import zipfile
from decimal import Decimal
from html import unescape
from pathlib import Path

from src.nucleo.apu import LineaApuEntrada, calcular_apu
from src.reportes.exportador_excel import exportar_apu_excel
from src.reportes.generador_pdf import _celda


def test_celda_pdf_conserva_texto_completo_y_escapa_markup() -> None:
    """La celda debe envolver el texto, no recortarlo, y escapar & y <."""
    descripcion = (
        "Hormigón estructural f'c=280 kg/cm2 con aditivo <plastificante> & fibra "
        "de refuerzo para losa de entrepiso del bloque académico norte"
    )
    celda = _celda(descripcion, nivel=2)

    texto_visible = unescape(celda.text).replace("\xa0", " ")
    assert descripcion in texto_visible
    assert len(texto_visible.strip()) > 100
    assert "<plastificante>" not in celda.text


def test_exportacion_excel_conserva_decimales_exactos(tmp_path: Path) -> None:
    """El número debe guardarse con todos sus decimales, sin pasar por float."""
    apu = calcular_apu(
        "APU-PREC",
        "Rubro de precisión",
        "u",
        [
            LineaApuEntrada(
                "MAT-1",
                "Material de precisión",
                "u",
                "MAT",
                Decimal("1"),
                Decimal("1234.567891"),
            )
        ],
        porcentaje_indirectos=Decimal("0"),
    )
    ruta = exportar_apu_excel(apu, tmp_path / "precision.xlsx")

    with zipfile.ZipFile(ruta) as archivo:
        hoja = archivo.read("xl/worksheets/sheet1.xml").decode("utf-8")

    assert "1234.567891" in hoja
