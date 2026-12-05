"""Importación de la columna Disciplinas en la plantilla de cuatro hojas (E2)."""

from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.importador_excel import (
    generar_plantilla_excel_importacion,
    importar_excel_a_sqlite,
)
from src.datos.modelos import AnalisisPrecioUnitario
from src.datos.repositorios import disciplinas_de_apu


def _id_apu(motor, codigo: str) -> int:
    with abrir_sesion(motor) as sesion:
        apu = sesion.scalar(
            select(AnalisisPrecioUnitario).where(
                AnalisisPrecioUnitario.codigo == codigo
            )
        )
        assert apu is not None
        return apu.id


def test_plantilla_declara_la_columna_disciplinas(tmp_path: Path) -> None:
    """La plantilla incluye el encabezado y las rutas válidas en Listas."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "plantilla.xlsx")
    libro = load_workbook(ruta)
    encabezados = [celda.value for celda in libro["APU"][1]]
    assert "Disciplinas" in encabezados
    rutas = [celda.value for celda in libro["Listas"]["D"] if celda.value]
    assert "ELECTRICA.DISTRIBUCION" in rutas
    assert "TELECOM.FIBRA_OPTICA" in rutas


def test_importar_rubros_con_disciplinas(tmp_path: Path) -> None:
    """Las disciplinas separadas por ';' se asignan al APU importado."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "con_disciplinas.xlsx")
    libro = load_workbook(ruta)
    hoja = libro["APU"]
    for fila in range(2, 6):
        hoja.cell(row=fila, column=12, value="CIVIL;ELECTRICA")
    libro.save(ruta)

    motor = inicializar_base_datos(tmp_path / "con_disciplinas.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.errores == []
        assert resultado.apus_importados == 1
        assert disciplinas_de_apu(motor, _id_apu(motor, "HOR-210")) == [
            "CIVIL",
            "ELECTRICA",
        ]
    finally:
        motor.dispose()


def test_disciplina_invalida_rechaza_la_fila(tmp_path: Path) -> None:
    """Una ruta que no existe se reporta y, en modo estricto, no se escribe nada."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "invalida.xlsx")
    libro = load_workbook(ruta)
    libro["APU"].cell(row=2, column=12, value="MECANICA")
    libro.save(ruta)

    motor = inicializar_base_datos(tmp_path / "invalida.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.apus_importados == 0
        assert any("MECANICA" in error for error in resultado.errores)
    finally:
        motor.dispose()


def test_plantilla_sin_columna_disciplinas_sigue_importando(tmp_path: Path) -> None:
    """La columna es opcional: una plantilla anterior debe seguir funcionando."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "sin_columna.xlsx")
    libro = load_workbook(ruta)
    libro["APU"].delete_cols(12)
    libro.save(ruta)

    motor = inicializar_base_datos(tmp_path / "sin_columna.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.errores == []
        assert resultado.apus_importados == 1
        assert disciplinas_de_apu(motor, _id_apu(motor, "HOR-210")) == []
    finally:
        motor.dispose()
