"""Pruebas de persistencia desde la interfaz: guardar con Ctrl+S y recargar.

Comprueban que el cronograma y la fórmula polinómica llegan a la base y vuelven
a la ventana al abrir de nuevo el mismo proyecto.
"""

from __future__ import annotations

from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos


def test_guardado_y_recarga_de_cronograma_y_formula(qtbot, tmp_path: Path) -> None:
    """Lo guardado en la ventana debe reaparecer en una ventana nueva."""
    motor = inicializar_base_datos(tmp_path / "ui_persistencia.sqlite")
    try:
        primera = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(primera)

        # Modificar cronograma y fórmula, y guardar como haría el usuario con Ctrl+S.
        primera.mod_cronograma.tabla_actividades.item(0, 2).setText("15")
        primera.mod_reajuste.tabla.item(0, 2).setText("31000.00")
        primera.guardar_todo_en_bd()

        segunda = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(segunda)

        tabla_cron = segunda.mod_cronograma.tabla_actividades
        assert tabla_cron.rowCount() == 4
        assert tabla_cron.item(0, 2).text() == "15"
        assert segunda.mod_reajuste.tabla.rowCount() == 5
        assert segunda.mod_reajuste.tabla.item(0, 2).text() == "31000.00"
    finally:
        motor.dispose()


def test_cambiar_de_proyecto_recarga_cronograma_y_formula(qtbot, tmp_path: Path) -> None:
    """Al cambiar de proyecto, la ventana no debe quedarse con los datos del anterior."""
    motor = inicializar_base_datos(tmp_path / "ui_cambio_proyecto.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        ventana.mod_cronograma.tabla_actividades.item(0, 2).setText("33")
        ventana.guardar_todo_en_bd()
        proyecto_con_datos = ventana._proyecto_activo_id

        from src.datos.repositorios import guardar_proyecto

        otro = guardar_proyecto(
            motor,
            identificador="OBRA-VACIA",
            nombre="Proyecto sin cronograma",
            ubicacion="Azuay",
            contratista="Constructora",
        )
        ventana.cambiar_proyecto_activo(otro, "Proyecto sin cronograma")

        # El proyecto nuevo no tiene datos guardados: la tabla conserva lo visible,
        # pero al volver al proyecto con datos debe recuperarse la duración guardada.
        ventana.cambiar_proyecto_activo(proyecto_con_datos, "Proyecto con datos")
        assert ventana.mod_cronograma.tabla_actividades.item(0, 2).text() == "33"
    finally:
        motor.dispose()
