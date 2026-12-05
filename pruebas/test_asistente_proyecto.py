"""Pruebas del asistente de proyecto nuevo (U5)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import Proyecto
from src.datos.repositorios import listar_apus_por_disciplina, listar_disciplinas
from src.ui.asistente_proyecto import AsistenteProyecto


def test_asistente_recorre_tres_pasos_y_devuelve_datos(qtbot, tmp_path: Path) -> None:
    """El asistente tiene tres páginas y recoge datos, disciplina y semillas."""
    motor = inicializar_base_datos(tmp_path / "asistente.sqlite")
    try:
        asistente = AsistenteProyecto(None, listar_disciplinas(motor), "PROY-001")
        qtbot.addWidget(asistente)

        assert len(asistente.pageIds()) == 3
        assert asistente.entrada_identificador.text() == "PROY-001"

        asistente.entrada_identificador.setText("OBRA-ASISTIDA")
        asistente.entrada_nombre.setText("Obra asistida")
        asistente.entrada_ubicacion.setText("Cuenca")
        asistente.combo_disciplina.setCurrentIndex(
            asistente.combo_disciplina.findData("ELECTRICA.DISTRIBUCION")
        )
        asistente.radio_semillas.setChecked(True)

        datos = asistente.datos()
        assert datos["identificador"] == "OBRA-ASISTIDA"
        assert datos["nombre"] == "Obra asistida"
        assert datos["disciplina"] == "ELECTRICA.DISTRIBUCION"
        assert datos["cargar_semillas"] is True
    finally:
        motor.dispose()


def test_crear_proyecto_guiado_guarda_disciplina_y_semillas(
    qtbot, tmp_path: Path
) -> None:
    """La creación desde el asistente respeta disciplina y carga semillas."""
    motor = inicializar_base_datos(tmp_path / "guiado.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        proyecto_id = ventana.crear_proyecto_guiado(
            {
                "identificador": "OBRA-ELEC-01",
                "nombre": "Obra eléctrica guiada",
                "ubicacion": "Cuenca",
                "contratista": "Constructora",
                "disciplina": "ELECTRICA",
                "cargar_semillas": True,
            }
        )

        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, proyecto_id)
            assert proyecto is not None
            assert proyecto.disciplina == "ELECTRICA"

        base = ventana.mod_base_precios.base_activa_id
        visibles = listar_apus_por_disciplina(motor, base, "ELECTRICA")
        assert len(visibles) == 15
    finally:
        motor.dispose()


def test_identificador_repetido_se_rechaza(qtbot, tmp_path: Path) -> None:
    """El asistente no sobrescribe un proyecto existente."""
    motor = inicializar_base_datos(tmp_path / "repetido.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        datos = {
            "identificador": "OBRA-DUP",
            "nombre": "Primera",
            "disciplina": "CIVIL",
            "cargar_semillas": False,
        }
        ventana.crear_proyecto_guiado(datos)
        with pytest.raises(ValueError, match="Ya existe"):
            ventana.crear_proyecto_guiado({**datos, "nombre": "Segunda"})

        with abrir_sesion(motor) as sesion:
            nombres = sesion.scalars(
                select(Proyecto.nombre).where(Proyecto.identificador == "OBRA-DUP")
            ).all()
        assert nombres == ["Primera"]
    finally:
        motor.dispose()


def test_accion_del_asistente_disponible(qtbot, tmp_path: Path) -> None:
    """La ventana ofrece el asistente en el menú y en la paleta."""
    motor = inicializar_base_datos(tmp_path / "accion.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        assert ventana.accion_proyecto_guiado is not None
        etiquetas = [comando.etiqueta for comando in ventana._comandos_disponibles()]
        assert "Nuevo proyecto guiado" in etiquetas
    finally:
        motor.dispose()
