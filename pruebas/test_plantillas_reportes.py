"""Pruebas de la hoja membretada y del tema Excel (fase F2)."""

from __future__ import annotations

import json
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook

import src.reportes.plantilla_excel as plantilla_excel
from src.nucleo.apu import LineaApuEntrada, calcular_apu
from src.reportes.exportador_excel import exportar_apu_excel
from src.reportes.generador_pdf import generar_pdf_apu
from src.reportes.membrete import (
    Firma,
    Membrete,
    bloque_firmas,
    cargar_membrete,
)
from src.reportes.plantilla_excel import (
    EstilosExcel,
    aplicar_membrete_impresion,
    cargar_estilos,
)


def _apu_demo():
    return calcular_apu(
        "APU-F2",
        "Rubro de prueba",
        "u",
        [LineaApuEntrada("MAT-1", "Cemento", "saco", "MAT", Decimal("1"), Decimal("8.5"))],
        porcentaje_indirectos=Decimal("20"),
    )


def test_membrete_ausente_devuelve_none(tmp_path: Path) -> None:
    """Sin archivo de configuración no hay membrete y el reporte no cambia."""
    assert cargar_membrete(tmp_path / "no_existe.json") is None


def test_membrete_carga_datos_y_firmas(tmp_path: Path) -> None:
    """Un JSON válido se convierte en configuración con firmas."""
    ruta = tmp_path / "membrete.json"
    ruta.write_text(
        json.dumps(
            {
                "entidad": "GAD de Prueba",
                "ruc": "0190000000001",
                "direccion": "Calle 1",
                "logo": "recursos/plantillas/inexistente.png",
                "firmas": [
                    {"rol": "Elaboró", "nombre": "Ana", "cargo": "Ingeniera"},
                    {"rol": "Aprobó", "nombre": "Luis", "cargo": "Director"},
                ],
            }
        ),
        encoding="utf-8",
    )

    configuracion = cargar_membrete(ruta)
    assert configuracion is not None
    assert configuracion.entidad == "GAD de Prueba"
    assert configuracion.logo is None  # el archivo no existe: no rompe
    assert len(configuracion.firmas) == 2
    assert configuracion.firmas[0] == Firma("Elaboró", "Ana", "Ingeniera")


def test_bloque_de_firmas_contiene_columnas() -> None:
    """El bloque de firmas devuelve elementos para imprimir."""
    configuracion = Membrete(
        entidad="GAD",
        firmas=(Firma("Elaboró"), Firma("Revisó"), Firma("Aprobó")),
    )
    elementos = bloque_firmas(configuracion)
    assert len(elementos) == 2  # espaciador + tabla
    assert bloque_firmas(Membrete(entidad="GAD")) == []


def test_pdf_con_membrete_se_genera(tmp_path: Path) -> None:
    """El PDF con hoja membretada debe generarse y ser válido."""
    configuracion = Membrete(
        entidad="GAD de Prueba",
        ruc="0190000000001",
        pie="Documento de prueba",
        firmas=(Firma("Elaboró"), Firma("Aprobó")),
    )
    destino = generar_pdf_apu(_apu_demo(), tmp_path / "apu_membrete.pdf", membrete=configuracion)
    contenido = destino.read_bytes()
    assert contenido.startswith(b"%PDF")
    assert len(contenido) > 1500


def test_estilos_por_defecto_y_personalizados(tmp_path: Path) -> None:
    """Sin archivo se usan los valores actuales; con archivo se respeta el tema."""
    base = cargar_estilos(tmp_path / "sin_estilos.json")
    assert base == EstilosExcel()

    ruta = tmp_path / "estilos.json"
    ruta.write_text(
        json.dumps({"color_primario": "AA0000", "fuente": "Arial", "tamano_titulo": 16}),
        encoding="utf-8",
    )
    personalizado = cargar_estilos(ruta)
    assert personalizado.color_primario == "AA0000"
    assert personalizado.fuente == "Arial"
    assert personalizado.tamano_titulo == 16
    assert personalizado.color_secundario == base.color_secundario


def test_membrete_de_impresion_en_hoja() -> None:
    """El membrete de Excel se escribe en encabezado y pie de impresión."""
    from openpyxl import Workbook

    hoja = Workbook().active
    aplicar_membrete_impresion(
        hoja,
        Membrete(entidad="GAD de Prueba", ruc="019", pie="Pie de prueba"),
    )
    assert "GAD de Prueba" in hoja.oddHeader.center.text
    assert "019" in hoja.oddHeader.center.text
    assert hoja.oddFooter.left.text == "Pie de prueba"
    assert "&P" in hoja.oddFooter.right.text


def test_exportacion_excel_aplica_membrete(tmp_path: Path, monkeypatch) -> None:
    """Al exportar con membrete configurado, el libro guarda encabezado de impresión."""
    configuracion = Membrete(entidad="GAD Exportado", pie="Pie exportado")
    monkeypatch.setattr(plantilla_excel, "cargar_membrete", lambda *_args, **_kwargs: configuracion)

    ruta = exportar_apu_excel(_apu_demo(), tmp_path / "apu.xlsx")
    libro = load_workbook(ruta)
    hoja = libro["APU"]
    assert "GAD Exportado" in hoja.oddHeader.center.text
    assert hoja.oddFooter.left.text == "Pie exportado"
