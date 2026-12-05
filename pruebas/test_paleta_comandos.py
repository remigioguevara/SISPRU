"""Pruebas de la paleta de comandos Ctrl+K y de la barra de estado."""

from __future__ import annotations

from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.ui.paleta_comandos import Comando, DialogoPaletaComandos


def test_paleta_filtra_y_ejecuta_comandos(qtbot) -> None:
    """El filtro reduce la lista y el comando elegido se ejecuta."""
    ejecutados: list[str] = []
    comandos = [
        Comando("Guardar todo", "Archivo", "Ctrl+S", lambda: ejecutados.append("guardar")),
        Comando("Exportar PDF", "Reportes", "", lambda: ejecutados.append("pdf")),
        Comando("Ir a Proyectos", "Navegación", "", lambda: ejecutados.append("ir")),
    ]
    dialogo = DialogoPaletaComandos(None, comandos)
    qtbot.addWidget(dialogo)
    assert len(dialogo.comandos_visibles()) == 3

    dialogo.entrada.setText("pdf")
    assert len(dialogo.comandos_visibles()) == 1

    dialogo.lista.setCurrentRow(0)
    dialogo._ejecutar()

    assert dialogo.comando_seleccionado() is not None
    assert dialogo.comando_seleccionado().etiqueta == "Exportar PDF"
    dialogo.comando_seleccionado().accion()
    assert ejecutados == ["pdf"]


def test_paleta_sin_coincidencias_no_ejecuta(qtbot) -> None:
    """Un filtro sin resultados deja la lista vacía y no ejecuta nada."""
    ejecutados: list[str] = []
    dialogo = DialogoPaletaComandos(
        None, [Comando("Guardar todo", "Archivo", "Ctrl+S", lambda: ejecutados.append("x"))]
    )
    qtbot.addWidget(dialogo)
    dialogo.entrada.setText("zzz")
    assert dialogo.comandos_visibles() == []
    dialogo._ejecutar()
    assert ejecutados == []


def test_ventana_ofrece_ctrl_k_y_contexto(qtbot, tmp_path: Path) -> None:
    """Ctrl+K está disponible y la barra muestra proyecto y disciplina."""
    motor = inicializar_base_datos(tmp_path / "paleta.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        assert ventana.accion_paleta.shortcut().toString() == "Ctrl+K"

        etiquetas = [comando.etiqueta for comando in ventana._comandos_disponibles()]
        assert "Guardar todo" in etiquetas
        navegacion = [
            comando
            for comando in ventana._comandos_disponibles()
            if comando.categoria == "Navegación"
        ]
        assert len(navegacion) == 8

        assert "CIVIL" in ventana._lbl_contexto.text()

        ventana.mod_proyectos.combo_disciplina.setCurrentIndex(
            ventana.mod_proyectos.combo_disciplina.findData("ELECTRICA")
        )
        assert "ELECTRICA" in ventana._lbl_contexto.text()
    finally:
        motor.dispose()
