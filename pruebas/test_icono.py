"""Pruebas de los iconos de la aplicación y de los recursos gráficos."""

from __future__ import annotations

from pathlib import Path

import pytest
from PIL import Image

from src.aplicacion import RUTA_ICONO, VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos

RAIZ = Path(__file__).resolve().parents[1]
VARIANTES = ("sispru", "sispru_carpeta", "sispru_entorno")


@pytest.mark.parametrize("nombre", VARIANTES)
def test_variantes_de_icono_con_tamanos_requeridos(nombre: str) -> None:
    """Cada variante debe traer 16 px y 256 px para explorador y barra de tareas."""
    ruta = RAIZ / "recursos" / f"{nombre}.ico"
    assert ruta.exists(), f"Falta recursos/{nombre}.ico"
    with Image.open(ruta) as icono:
        tamanos = set(icono.info.get("sizes", set()))
    assert (16, 16) in tamanos
    assert (256, 256) in tamanos


def test_png_maestro_existe_y_es_cuadrado() -> None:
    """El PNG de origen debe existir a 1024 px."""
    ruta = RAIZ / "recursos" / "icono_sispru.png"
    assert ruta.exists()
    with Image.open(ruta) as imagen:
        assert imagen.size == (1024, 1024)


def test_ventana_principal_muestra_el_icono(qtbot, tmp_path: Path) -> None:
    """La ventana debe cargar el icono del proyecto."""
    motor = inicializar_base_datos(tmp_path / "icono.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        assert not ventana.windowIcon().isNull()
        assert RUTA_ICONO.exists()
    finally:
        motor.dispose()
