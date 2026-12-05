"""Pruebas de la fase F6: ayuda de reportes, migración 0002 y recorrido único."""

from __future__ import annotations

from pathlib import Path

import src.datos.conexion as conexion
from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.nucleo.jerarquia import recorrer_capitulos
from src.nucleo.presupuesto import CapituloEntrada


def test_recorrido_de_jerarquia_en_preorden() -> None:
    """El recorrido único cede capítulo antes que sus subcapítulos."""
    arbol = [
        CapituloEntrada(
            codigo="01",
            descripcion="A",
            subcapitulos=[
                CapituloEntrada(codigo="01.1", descripcion="B"),
                CapituloEntrada(codigo="01.2", descripcion="C"),
            ],
        ),
        CapituloEntrada(codigo="02", descripcion="D"),
    ]

    recorrido = [(nivel, cap.codigo) for nivel, cap in recorrer_capitulos(arbol)]

    assert recorrido == [(0, "01"), (1, "01.1"), (1, "01.2"), (0, "02")]


def test_ya_no_existe_la_migracion_manual_de_columnas() -> None:
    """La migración de columnas vive en Alembic, no en el arranque."""
    assert not hasattr(conexion, "_migrar_columnas_faltantes_sqlite")
    assert not hasattr(conexion, "_MIGRACIONES_COLUMNAS_FASE11")


def test_guia_de_reportes_abre_el_centro_de_ayuda(qtbot, tmp_path: Path) -> None:
    """La acción del menú Reportes abre el tema de reportes."""
    motor = inicializar_base_datos(tmp_path / "ayuda_reportes.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        ventana.accion_guia_reportes.trigger()

        dialogo = ventana._dialogo_ayuda
        assert dialogo is not None
        assert dialogo.isVisible()
        assert "Reportes" in dialogo.visor_contenido.toPlainText()
    finally:
        motor.dispose()
