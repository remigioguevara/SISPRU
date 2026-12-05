"""Pruebas de la plantilla de importación de cuatro hojas (fase F3)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from openpyxl import Workbook, load_workbook

from src.datos.conexion import inicializar_base_datos
from src.datos.importador_excel import (
    VERSION_PLANTILLA,
    generar_plantilla_excel_importacion,
    importar_excel_a_sqlite,
)
from src.datos.repositorios import cargar_ultimo_apu


def _libro_nuevo(
    ruta: Path,
    columnas_apu: list[str],
    filas_apu: list[list[object]],
    version: int = VERSION_PLANTILLA,
) -> Path:
    wb = Workbook()
    ws_inst = wb.active
    ws_inst.title = "Instrucciones"
    ws_inst["A2"] = f"Versión de plantilla: {version}"
    ws_apu = wb.create_sheet("APU")
    ws_apu.append(columnas_apu)
    for fila in filas_apu:
        ws_apu.append(fila)
    wb.save(ruta)
    return ruta


COLUMNAS_ESTANDAR = [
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

FILA_VALIDA = ["APU-OK", "Rubro válido", "u", "Materiales", "MAT-1", "Cemento", "saco", 7, 1, "DIRECTO", 8.5]


def test_plantilla_tiene_cuatro_hojas_y_version(tmp_path: Path) -> None:
    """La plantilla incluye instrucciones, datos, listas y la versión declarada."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "plantilla.xlsx")
    wb = load_workbook(ruta)

    assert set(wb.sheetnames) == {"Instrucciones", "Presupuesto", "APU", "Listas"}
    assert f"Versión de plantilla: {VERSION_PLANTILLA}" in wb["Instrucciones"]["A2"].value
    assert wb["Listas"].sheet_state == "hidden"


def test_plantilla_oficial_importa_sin_errores(tmp_path: Path) -> None:
    """La plantilla generada por SISPRU se importa sin rechazos."""
    ruta = generar_plantilla_excel_importacion(tmp_path / "plantilla.xlsx")
    motor = inicializar_base_datos(tmp_path / "importado.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.errores == []
        assert resultado.filas_rechazadas == 0
        assert resultado.apus_importados == 1
        assert resultado.capitulos_importados == 2
        assert resultado.rubros_importados == 3
        assert cargar_ultimo_apu(motor) is not None
    finally:
        motor.dispose()


def test_columnas_reordenadas_se_leen_por_nombre(tmp_path: Path) -> None:
    """Mover las columnas de sitio no altera el resultado: se leen por encabezado."""
    columnas = [
        "Tarifa_USD",
        "Cantidad",
        "Codigo_APU",
        "Descripcion_APU",
        "Unidad_APU",
        "Grupo",
        "Codigo_Recurso",
        "Descripcion_Recurso",
        "Unidad_Recurso",
        "Rendimiento",
        "Modo_Rendimiento",
    ]
    fila = [8.5, 7, "APU-OK", "Rubro válido", "u", "Materiales", "MAT-1", "Cemento", "saco", 1, "DIRECTO"]
    ruta = _libro_nuevo(tmp_path / "reordenado.xlsx", columnas, [fila])

    motor = inicializar_base_datos(tmp_path / "reordenado.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert resultado.errores == []
        assert resultado.apus_importados == 1
        cargado = cargar_ultimo_apu(motor)
        assert cargado is not None
        _cod, _desc, _und, lineas = cargado
        assert lineas[0].tarifa == Decimal("8.5")
        assert lineas[0].cantidad == Decimal("7")
    finally:
        motor.dispose()


def test_columna_faltante_produce_error_claro(tmp_path: Path) -> None:
    """Si falta una columna obligatoria, se informa cuál y no se importa nada."""
    columnas = [c for c in COLUMNAS_ESTANDAR if c != "Cantidad"]
    fila = [v for c, v in zip(COLUMNAS_ESTANDAR, FILA_VALIDA, strict=True) if c != "Cantidad"]
    ruta = _libro_nuevo(tmp_path / "sin_cantidad.xlsx", columnas, [fila])

    motor = inicializar_base_datos(tmp_path / "sin_cantidad.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert any("Cantidad" in error for error in resultado.errores)
        assert any("APU" in error for error in resultado.errores)
        assert cargar_ultimo_apu(motor) is None
    finally:
        motor.dispose()


def test_cantidad_no_numerica_rechaza_la_fila(tmp_path: Path) -> None:
    """Una fila con texto en Cantidad se reporta con su número y se descarta."""
    fila_mala = ["APU-MAL", "Rubro malo", "u", "Materiales", "MAT-2", "Arena", "m3", "mucho", 1, "DIRECTO", 5]
    ruta = _libro_nuevo(tmp_path / "fila_mala.xlsx", COLUMNAS_ESTANDAR, [FILA_VALIDA, fila_mala])

    motor = inicializar_base_datos(tmp_path / "fila_mala.sqlite")
    try:
        estricto = importar_excel_a_sqlite(ruta, motor)
        assert any("fila 3" in error for error in estricto.errores)
        assert estricto.apus_importados == 0  # modo estricto no escribe nada
        assert cargar_ultimo_apu(motor) is None

        tolerante = importar_excel_a_sqlite(ruta, motor, modo_estricto=False)
        assert tolerante.apus_importados == 1
        assert tolerante.filas_rechazadas == 1
    finally:
        motor.dispose()


def test_version_de_plantilla_no_soportada(tmp_path: Path) -> None:
    """Una plantilla de otra versión se rechaza con mensaje explícito."""
    ruta = _libro_nuevo(
        tmp_path / "version_vieja.xlsx", COLUMNAS_ESTANDAR, [FILA_VALIDA], version=99
    )
    motor = inicializar_base_datos(tmp_path / "version.sqlite")
    try:
        resultado = importar_excel_a_sqlite(ruta, motor)
        assert any("99" in error and "versión" in error.lower() for error in resultado.errores)
        assert cargar_ultimo_apu(motor) is None
    finally:
        motor.dispose()
