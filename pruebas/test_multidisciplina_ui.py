"""Pruebas de interfaz de multidisciplinariedad (combo, filtro y etiquetado)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import Proyecto
from src.datos.repositorios import (
    asignar_disciplinas_apu,
    guardar_apu_en_bd,
    listar_disciplinas,
    obtener_o_crear_base_default,
)
from src.nucleo.apu import LineaApuEntrada, calcular_apu
from src.ui.modulos.dialogo_disciplinas import DialogoDisciplinas


def _apu(codigo: str) -> object:
    linea = LineaApuEntrada(
        codigo_recurso="MAT-1",
        descripcion="Material base",
        unidad="u",
        grupo="MAT",
        cantidad=Decimal("1"),
        tarifa=Decimal("10"),
    )
    return calcular_apu(codigo, f"Rubro {codigo}", "u", [linea])


def test_combo_de_disciplina_guarda_y_recupera(qtbot, tmp_path: Path) -> None:
    """El combo jerárquico persiste la ruta elegida y la restaura al seleccionar."""
    motor = inicializar_base_datos(tmp_path / "combo.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        modulo = ventana.mod_proyectos

        # Las disciplinas madre y sus especialidades están en el combo.
        assert modulo.combo_disciplina.findData("ELECTRICA.DISTRIBUCION") >= 0
        assert modulo.combo_disciplina.findData("TELECOM.FIBRA_OPTICA") >= 0

        modulo.combo_disciplina.setCurrentIndex(
            modulo.combo_disciplina.findData("ELECTRICA.DISTRIBUCION")
        )
        modulo.entrada_identificador.setText("OBRA-UI-ELEC")
        modulo.entrada_nombre.setText("Proyecto eléctrico de UI")
        proyecto_id = modulo.guardar_actual()
        assert proyecto_id is not None

        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, proyecto_id)
            assert proyecto is not None
            assert proyecto.disciplina == "ELECTRICA.DISTRIBUCION"

        # Al volver a seleccionar la fila, el combo muestra la ruta guardada.
        modulo.recargar()
        fila = next(
            indice for indice, p in enumerate(modulo._proyectos) if p.id == proyecto_id
        )
        modulo.tabla.selectRow(fila)
        assert modulo.combo_disciplina.currentData() == "ELECTRICA.DISTRIBUCION"
    finally:
        motor.dispose()


def test_filtro_de_biblioteca_por_disciplina(qtbot, tmp_path: Path) -> None:
    """La biblioteca muestra los rubros de la disciplina y los comunes."""
    motor = inicializar_base_datos(tmp_path / "filtro.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        pozo = guardar_apu_en_bd(motor, _apu("POZO-01"), base_id=base)
        electrico = guardar_apu_en_bd(motor, _apu("ELEC-01"), base_id=base)
        telecom = guardar_apu_en_bd(motor, _apu("TEL-01"), base_id=base)
        asignar_disciplinas_apu(motor, pozo, ["CIVIL", "ELECTRICA", "TELECOM"])
        asignar_disciplinas_apu(motor, electrico, ["ELECTRICA"])
        asignar_disciplinas_apu(motor, telecom, ["TELECOM"])

        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        modulo = ventana.mod_base_precios
        modulo.recargar_bases()

        modulo.combo_disciplina.setCurrentIndex(
            modulo.combo_disciplina.findData("ELECTRICA")
        )
        codigos = [
            modulo.tabla_apus.item(fila, 0).text()
            for fila in range(modulo.tabla_apus.rowCount())
        ]
        assert "ELEC-01" in codigos
        assert "POZO-01" in codigos
        assert "TEL-01" not in codigos

        modulo.combo_disciplina.setCurrentIndex(0)  # Todas
        codigos = [
            modulo.tabla_apus.item(fila, 0).text()
            for fila in range(modulo.tabla_apus.rowCount())
        ]
        assert set(codigos) == {"ELEC-01", "POZO-01", "TEL-01"}
    finally:
        motor.dispose()


def test_dialogo_de_insercion_filtra_por_disciplina(qtbot, tmp_path: Path) -> None:
    """«Insertar desde Base» solo ofrece rubros de la disciplina del proyecto."""
    motor = inicializar_base_datos(tmp_path / "insercion.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        pozo = guardar_apu_en_bd(motor, _apu("POZO-01"), base_id=base)
        telecom = guardar_apu_en_bd(motor, _apu("TEL-01"), base_id=base)
        asignar_disciplinas_apu(motor, pozo, ["CIVIL", "ELECTRICA"])
        asignar_disciplinas_apu(motor, telecom, ["TELECOM"])

        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        ventana.mod_proyectos.combo_disciplina.setCurrentIndex(
            ventana.mod_proyectos.combo_disciplina.findData("ELECTRICA")
        )

        codigos = {
            apu.codigo for apu in ventana.mod_presupuesto.apus_disponibles_para_insertar()
        }
        assert codigos == {"POZO-01"}
    finally:
        motor.dispose()


def test_dialogo_de_disciplinas_refleja_la_seleccion(qtbot, tmp_path: Path) -> None:
    """El diálogo precarga las disciplinas del rubro y devuelve las marcadas."""
    motor = inicializar_base_datos(tmp_path / "dialogo.sqlite")
    try:
        disciplinas = listar_disciplinas(motor)
        dialogo = DialogoDisciplinas(None, disciplinas, ["ELECTRICA", "CIVIL"])
        qtbot.addWidget(dialogo)
        assert set(dialogo.seleccionadas()) == {"CIVIL", "ELECTRICA"}
    finally:
        motor.dispose()
