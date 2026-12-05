"""Pruebas de la validación en línea (U4): rojo y tooltip, sin diálogos."""

from __future__ import annotations

from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.ui.validacion_visual import motivo_decimal

ROJO = "#fee2e2"


def test_motivo_decimal_detecta_errores() -> None:
    """El motivo distingue vacío, texto, negativo y coma decimal válida."""
    assert motivo_decimal("12.5") is None
    assert motivo_decimal("12,5") is None
    assert motivo_decimal("") is not None
    assert motivo_decimal("abc") is not None
    assert motivo_decimal("-1") is not None


def test_tabla_apu_marca_y_limpia_la_celda(qtbot, tmp_path: Path) -> None:
    """Una cantidad inválida se pinta en rojo y se limpia al corregirla."""
    motor = inicializar_base_datos(tmp_path / "validacion_apu.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        tabla = ventana.mod_apu.tabla

        tabla.item(0, 3).setText("abc")
        ventana.mod_apu._al_editar_celda(0, 3)

        item = tabla.item(0, 3)
        assert item.background().color().name() == ROJO
        assert "número" in item.toolTip()

        item.setText("12.5")
        ventana.mod_apu._al_editar_celda(0, 3)

        assert tabla.item(0, 3).toolTip() == ""
        assert tabla.item(0, 3).background().color().name() != ROJO
    finally:
        motor.dispose()


def test_arbol_marca_y_limpia_la_cantidad(qtbot, tmp_path: Path) -> None:
    """La cantidad inválida del rubro se pinta en rojo sin perder la fila."""
    motor = inicializar_base_datos(tmp_path / "validacion_arbol.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        modulo = ventana.mod_presupuesto

        nodo = modulo.arbol.topLevelItem(0).child(0)
        nodo.setText(3, "xx")

        assert nodo.toolTip(3) != ""
        assert nodo.background(3).color().name() == ROJO

        nodo.setText(3, "7.5")
        qtbot.wait(50)

        nuevo = modulo.arbol.topLevelItem(0).child(0)
        assert nuevo.toolTip(3) == ""
        assert nuevo.background(3).color().name() != ROJO
    finally:
        motor.dispose()
