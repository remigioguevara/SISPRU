"""Pruebas de las etiquetas descriptivas de grupos (EQ, MO, MAT, TR, SUB).

Los códigos siguen siendo la identidad almacenada; estas pruebas garantizan que
solo cambia lo que se muestra al usuario.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from sqlalchemy import select

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.importador_excel import importar_excel_a_sqlite
from src.datos.modelos import ComponenteApu
from src.nucleo.etiquetas import (
    ETIQUETAS_GRUPO,
    codigo_grupo,
    etiqueta_grupo,
)


def test_etiquetas_mapean_codigos_conocidos() -> None:
    """Cada código tiene una etiqueta descriptiva en español."""
    assert etiqueta_grupo("EQ") == "Equipo"
    assert etiqueta_grupo("MO") == "Mano de obra"
    assert etiqueta_grupo("MAT") == "Materiales"
    assert etiqueta_grupo("TR") == "Transporte"
    assert etiqueta_grupo("SUB") == "Subanálisis"
    assert etiqueta_grupo("") == ""
    assert etiqueta_grupo("OTRO") == "OTRO"


def test_codigo_grupo_acepta_codigo_y_etiqueta() -> None:
    """La normalización admite ambas formas y rechaza lo desconocido."""
    assert codigo_grupo("MAT") == "MAT"
    assert codigo_grupo("materiales") == "MAT"
    assert codigo_grupo("Mano de obra") == "MO"
    assert codigo_grupo("Equipo") == "EQ"
    assert codigo_grupo("transporte") == "TR"
    assert codigo_grupo("Subanálisis") == "SUB"
    assert codigo_grupo("desconocido") is None
    assert codigo_grupo(None) is None


def test_combo_de_apu_muestra_etiquetas_y_guarda_codigos(qtbot, tmp_path: Path) -> None:
    """El desplegable del APU muestra texto legible pero conserva el código como dato."""
    motor = inicializar_base_datos(tmp_path / "etiquetas_apu.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        combo = ventana.mod_apu.tabla.cellWidget(0, 0)
        assert combo is not None
        textos = [combo.itemText(i) for i in range(combo.count())]
        datos = [combo.itemData(i) for i in range(combo.count())]

        assert "Equipo" in textos
        assert "Materiales" in textos
        assert "EQ" not in textos
        assert datos == list(ETIQUETAS_GRUPO)
    finally:
        motor.dispose()


def test_desglose_de_presupuesto_muestra_etiquetas(qtbot, tmp_path: Path) -> None:
    """La tabla de desglose debe escribir el nombre del grupo, no el código."""
    motor = inicializar_base_datos(tmp_path / "etiquetas_desglose.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        ventana.aceptar_datos_de_ejemplo()
        ventana.guardar_todo_en_bd()
        ventana.mod_presupuesto.recalcular()

        tabla = ventana.mod_presupuesto.tabla_desglose
        assert tabla.rowCount() > 0
        valores = {
            tabla.item(i, 0).text()
            for i in range(tabla.rowCount())
            if tabla.item(i, 0) is not None
        }
        assert valores
        assert valores <= set(ETIQUETAS_GRUPO.values())
        assert "Equipo" in valores or "Materiales" in valores
    finally:
        motor.dispose()


def test_importador_acepta_etiqueta_de_grupo(tmp_path: Path) -> None:
    """Una plantilla que escriba «Equipo» debe guardarse como código EQ."""
    motor = inicializar_base_datos(tmp_path / "etiquetas_import.sqlite")
    try:
        wb = Workbook()
        ws = wb.active
        ws.title = "APU"
        ws.append(
            [
                "Codigo_APU",
                "Descripcion_APU",
                "Unidad_APU",
                "Grupo",
                "Codigo_Recurso",
                "Descripcion_Recurso",
                "Unidad_Recurso",
                "Cantidad",
                "Rendimiento",
                "Modo_Rendimiento",
                "Tarifa_USD",
            ]
        )
        ws.append(["APU-EQ", "Rubro", "u", "Equipo", "EQ-01", "Concretera", "h", 1, 1, "DIRECTO", 6])
        ruta = tmp_path / "apu_etiqueta.xlsx"
        wb.save(ruta)

        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.apus_importados == 1
        assert not any("no reconocido" in aviso for aviso in resultado.advertencias)

        with abrir_sesion(motor) as sesion:
            grupos = set(sesion.scalars(select(ComponenteApu.grupo)).all())
        assert grupos == {"EQ"}
    finally:
        motor.dispose()
