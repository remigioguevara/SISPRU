"""Pruebas de la fase D3: los datos de ejemplo no deben persistirse como reales."""

from __future__ import annotations

from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import (
    cargar_cronograma_de_bd,
    cargar_formula_de_bd,
    cargar_planilla_de_bd,
    cargar_presupuesto_de_bd,
    cargar_ultimo_apu,
)


def test_guardar_sin_editar_no_persiste_los_datos_de_ejemplo(qtbot, tmp_path: Path) -> None:
    """Guardar sin tocar nada no debe escribir ninguno de los cuatro módulos demo."""
    motor = inicializar_base_datos(tmp_path / "demo.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        assert ventana.mod_apu.datos_de_ejemplo is True
        assert ventana.mod_presupuesto.datos_de_ejemplo is True
        assert ventana.mod_cronograma.datos_de_ejemplo is True
        assert ventana.mod_reajuste.datos_de_ejemplo is True

        ventana.guardar_todo_en_bd()

        assert cargar_ultimo_apu(motor) is None
        assert cargar_presupuesto_de_bd(motor, proyecto_id=ventana._proyecto_activo_id) is None
        assert cargar_cronograma_de_bd(motor, proyecto_id=ventana._proyecto_activo_id) is None
        assert cargar_formula_de_bd(motor, proyecto_id=ventana._proyecto_activo_id) is None
        assert cargar_planilla_de_bd(motor, proyecto_id=ventana._proyecto_activo_id) is None
    finally:
        motor.dispose()


def test_aceptar_datos_de_ejemplo_permite_guardarlos(qtbot, tmp_path: Path) -> None:
    """La acción explícita del menú convierte el ejemplo en dato real y lo guarda."""
    motor = inicializar_base_datos(tmp_path / "demo_aceptado.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        ventana.aceptar_datos_de_ejemplo()
        ventana.guardar_todo_en_bd()

        assert cargar_ultimo_apu(motor) is not None
        assert (
            cargar_presupuesto_de_bd(motor, proyecto_id=ventana._proyecto_activo_id)
            is not None
        )
        assert (
            cargar_cronograma_de_bd(motor, proyecto_id=ventana._proyecto_activo_id)
            is not None
        )
        assert (
            cargar_formula_de_bd(motor, proyecto_id=ventana._proyecto_activo_id) is not None
        )
    finally:
        motor.dispose()


def test_editar_el_apu_habilita_su_guardado(qtbot, tmp_path: Path) -> None:
    """Editar una celda del APU la marca como dato real y permite persistirla."""
    motor = inicializar_base_datos(tmp_path / "demo_apu.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        ventana.mod_apu.tabla.item(0, 2).setText("Concretera 1 saco (editada)")
        assert ventana.mod_apu.datos_de_ejemplo is False

        ventana.guardar_todo_en_bd()

        assert cargar_ultimo_apu(motor) is not None
    finally:
        motor.dispose()


def test_editar_habilita_el_guardado(qtbot, tmp_path: Path) -> None:
    """Al editar una celda, el módulo deja de ser dato de ejemplo y se guarda."""
    motor = inicializar_base_datos(tmp_path / "demo_editado.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        ventana.mod_cronograma.tabla_actividades.item(0, 2).setText("12")
        assert ventana.mod_cronograma.datos_de_ejemplo is False

        ventana.guardar_todo_en_bd()

        cargado = cargar_cronograma_de_bd(motor, proyecto_id=ventana._proyecto_activo_id)
        assert cargado is not None
        _, actividades, _ = cargado
        assert actividades[0].duracion_dias == 12
    finally:
        motor.dispose()
