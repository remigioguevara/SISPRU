"""Pruebas de persistencia CRUD SQLite, plantilla Excel, importador .xlsx y recarga UI."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.importador_excel import (
    generar_plantilla_excel_importacion,
    importar_excel_a_sqlite,
)
from src.datos.repositorios import cargar_presupuesto_de_bd, cargar_ultimo_apu


def test_plantilla_e_importacion_excel_a_sqlite(tmp_path: Path) -> None:
    """Genera la plantilla Excel, la importa a SQLite y valida los datos recuperados."""
    ruta_xlsx = generar_plantilla_excel_importacion(tmp_path / "plantilla.xlsx")
    assert ruta_xlsx.exists()

    motor = inicializar_base_datos(tmp_path / "importado.sqlite")
    try:
        res = importar_excel_a_sqlite(ruta_xlsx, motor)
        assert res.apus_importados == 1
        assert res.capitulos_importados == 2
        assert res.rubros_importados == 3

        apu = cargar_ultimo_apu(motor)
        assert apu is not None
        cod, _desc, und, lineas = apu
        assert cod == "HOR-210"
        assert und == "m3"
        assert len(lineas) == 4

        pres = cargar_presupuesto_de_bd(motor)
        assert pres is not None
        caps, ind = pres
        assert len(caps) == 2
        assert ind == Decimal("20.000000")
    finally:
        motor.dispose()


def test_guardar_y_recargar_entre_sesiones_ui(qtbot, tmp_path: Path) -> None:
    """Guarda cambios desde VentanaPrincipalSispru (Ctrl+S) y los recupera al reabrir."""
    ruta_bd = tmp_path / "persistencia_ui.sqlite"

    # Sesión 1: modificar código de APU, agregar un rubro y guardar
    v1 = VentanaPrincipalSispru(ruta_bd=ruta_bd)
    qtbot.addWidget(v1)
    v1.mod_apu.entrada_codigo.setText("HOR-280-ESPECIAL")
    v1.mod_presupuesto.btn_agregar_rubro.click()
    total_guardado = v1.mod_presupuesto.ultimo_resultado.total_general  # type: ignore[union-attr]
    v1.accion_guardar.trigger()
    v1.close()

    # Sesión 2: abrir nueva instancia sobre la misma SQLite y verificar recuperación exacta
    v2 = VentanaPrincipalSispru(ruta_bd=ruta_bd)
    qtbot.addWidget(v2)
    assert v2.mod_apu.entrada_codigo.text() == "HOR-280-ESPECIAL"
    assert v2.mod_presupuesto.ultimo_resultado is not None
    assert v2.mod_presupuesto.ultimo_resultado.total_general == total_guardado
    v2.close()
