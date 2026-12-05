"""Pruebas de validación de los importadores (Excel y legacy).

Cubren las tareas C8 y C9 del plan: números con formato localizado, avisos por
valores inválidos, conservación del % de indirectos y reporte de valores no
numéricos en el migrador.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook
from sqlalchemy import select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.importador_excel import _dec, importar_excel_a_sqlite
from src.datos.migrador_legacy import (
    ResultadoMigracion,
    _a_decimal,
    _a_entero,
)
from src.datos.modelos import ItemPresupuesto, Proyecto
from src.datos.repositorios import obtener_o_crear_proyecto_default


def test_dec_interpreta_formatos_localizados() -> None:
    """La coma decimal ecuatoriana no debe convertirse en cero."""
    assert _dec("1.234,56") == Decimal("1234.56")
    assert _dec("1,234.56") == Decimal("1234.56")
    assert _dec("1,5") == Decimal("1.5")
    assert _dec("1234.56") == Decimal("1234.56")
    assert _dec(" 8,35 ") == Decimal("8.35")
    assert _dec("texto") == Decimal("0")
    assert _dec(8.5) == Decimal("8.5")


def _libro_presupuesto(ruta: Path, filas: list[list[object]]) -> None:
    wb = Workbook()
    ws = wb.active
    ws.title = "Presupuesto"
    ws.append(
        [
            "Codigo_Capitulo",
            "Descripcion_Capitulo",
            "Item",
            "Codigo_Rubro",
            "Descripcion_Rubro",
            "Unidad",
            "Cantidad",
            "Costo_Directo_USD",
        ]
    )
    for fila in filas:
        ws.append(fila)
    wb.save(ruta)


def test_importacion_conserva_el_porcentaje_del_proyecto(tmp_path: Path) -> None:
    """Importar no debe sobrescribir el % de indirectos ya configurado."""
    motor = inicializar_base_datos(tmp_path / "importacion.sqlite")
    try:
        proyecto_id = obtener_o_crear_proyecto_default(motor)
        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, proyecto_id)
            assert proyecto is not None
            proyecto.porcentaje_indirectos = Decimal("18.5")

        ruta = tmp_path / "presupuesto.xlsx"
        _libro_presupuesto(ruta, [["01", "OBRA", "1.1", "RUB-A", "Rubro", "m3", "1.234,56", "95,50"]])

        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.rubros_importados == 1

        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, proyecto_id)
            assert proyecto is not None
            assert proyecto.porcentaje_indirectos == Decimal("18.500000")
            item = sesion.scalar(
                select(ItemPresupuesto).where(ItemPresupuesto.codigo == "RUB-A")
            )
            assert item is not None
            assert item.cantidad == Decimal("1234.560000")
            assert item.costo_directo == Decimal("95.500000")
    finally:
        motor.dispose()


def test_formato_antiguo_muestra_aviso_de_retiro(tmp_path: Path) -> None:
    """Un archivo sin hoja Instrucciones se importa, pero avisa del retiro."""
    motor = inicializar_base_datos(tmp_path / "formato_antiguo.sqlite")
    try:
        ruta = tmp_path / "presupuesto_viejo.xlsx"
        _libro_presupuesto(ruta, [["01", "OBRA", "1.1", "RUB-A", "Rubro", "m3", 1, 10]])

        resultado = importar_excel_a_sqlite(ruta, motor)

        assert resultado.rubros_importados == 1
        assert any("Formato anterior" in aviso for aviso in resultado.advertencias)
    finally:
        motor.dispose()


def test_importacion_avisa_de_grupo_desconocido(tmp_path: Path) -> None:
    """Un grupo no reconocido debe quedar registrado en las advertencias."""
    motor = inicializar_base_datos(tmp_path / "importacion_avisos.sqlite")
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
        ws.append(["APU-1", "Rubro", "u", "XX", "R-1", "Recurso", "u", 1, 1, "RARO", 2.5])
        ruta = tmp_path / "apu.xlsx"
        wb.save(ruta)

        resultado = importar_excel_a_sqlite(ruta, motor)
        assert any("no reconocido" in aviso for aviso in resultado.advertencias)
        assert resultado.apus_importados == 1
    finally:
        motor.dispose()


def test_migrador_reporta_valores_no_numericos() -> None:
    """Un valor ilegible debe contarse y advertirse, no convertirse en cero en silencio."""
    resultado = ResultadoMigracion(archivo_origen=Path("Indices.pro"))

    assert _a_decimal("abc", resultado=resultado, campo="ValorIndice.Valor") == Decimal("0")
    assert _a_entero("xx", resultado=resultado, campo="ValorIndice.Anio") == 0

    assert resultado.valores_no_numericos == 2
    assert len(resultado.advertencias) == 2
    assert "ValorIndice.Valor" in resultado.advertencias[0]


def test_migrador_no_reporta_valores_correctos() -> None:
    """Los valores válidos no deben generar avisos."""
    resultado = ResultadoMigracion(archivo_origen=Path("Indices.pro"))

    assert _a_decimal("123.45", resultado=resultado, campo="Valor") == Decimal("123.45")
    assert _a_entero("2026", resultado=resultado, campo="Anio") == 2026
    assert resultado.valores_no_numericos == 0
    assert resultado.advertencias == []
