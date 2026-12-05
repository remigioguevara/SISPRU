"""Pruebas de la fase D: ayuda coherente, norma conectada y opción muerta retirada."""

from __future__ import annotations

from pathlib import Path

import src.aplicacion as modulo_aplicacion
from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.ui.modulos.contenido_ayuda import TEMAS_AYUDA


def test_ayuda_numera_las_ocho_pestanas() -> None:
    """El flujo de la ayuda debe coincidir con las pestañas reales."""
    introduccion = TEMAS_AYUDA[0].html
    assert "Pestaña 8 — Índices" in introduccion
    assert "Pestaña 4 — Análisis de Precios" in introduccion
    # La numeración antigua (5 pestañas) no debe quedar.
    assert "Pestaña 1 — Análisis de Precios" not in introduccion
    assert "Pestaña 2 — Presupuesto" not in introduccion


def test_guardado_evalua_el_procedimiento_de_obra(qtbot, tmp_path: Path, monkeypatch) -> None:
    """Al guardar debe clasificarse el procedimiento con el presupuesto vigente."""
    motor = inicializar_base_datos(tmp_path / "procedimiento.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        llamadas: list[object] = []
        original = modulo_aplicacion.evaluar_procedimiento_obra

        def espia(presupuesto_referencial, *args, **kwargs):
            llamadas.append(presupuesto_referencial)
            return original(presupuesto_referencial, *args, **kwargs)

        monkeypatch.setattr(modulo_aplicacion, "evaluar_procedimiento_obra", espia)

        ventana.guardar_todo_en_bd()

        assert llamadas
        assert llamadas[0] == ventana.mod_presupuesto.ultimo_resultado.total_general
    finally:
        motor.dispose()


def test_combo_de_procedimiento_sin_regimen_especial(qtbot, tmp_path: Path) -> None:
    """La opción que el motor nunca produce no debe ofrecerse al usuario."""
    motor = inicializar_base_datos(tmp_path / "combo.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        combo = ventana.mod_proyectos.combo_procedimiento
        opciones = [combo.itemText(i) for i in range(combo.count())]
        assert "REGIMEN_ESPECIAL" not in opciones
        assert "LICITACION_OBRA" in opciones
    finally:
        motor.dispose()
