"""Pruebas del comportamiento de hilos en las exportaciones de la ventana principal.

Garantizan que el recálculo —que toca widgets Qt— ocurre en el hilo de la GUI,
mientras que la escritura del archivo se ejecuta en el hilo de trabajo.
"""

from __future__ import annotations

import threading
from pathlib import Path

import src.aplicacion as modulo_aplicacion
from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos


class _DialogoFalso:
    """Sustituye a QFileDialog para no abrir ventanas en las pruebas."""

    ruta: Path = Path("salida.pdf")

    @staticmethod
    def getSaveFileName(*args, **kwargs):  # noqa: ARG004, ANN002, ANN003
        return str(_DialogoFalso.ruta), ""


def test_exportacion_calcula_en_el_hilo_gui_y_escribe_aparte(
    qtbot, tmp_path: Path, monkeypatch
) -> None:
    """El recálculo debe ocurrir en el hilo principal; el archivo, en el de trabajo."""
    motor = inicializar_base_datos(tmp_path / "hilo_exportacion.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        hilos: dict[str, int] = {}
        recalcular_original = ventana.mod_apu.recalcular

        def recalcular_espia():
            hilos["calculo"] = threading.get_ident()
            return recalcular_original()

        monkeypatch.setattr(ventana.mod_apu, "recalcular", recalcular_espia)

        destino = tmp_path / "APU.pdf"
        _DialogoFalso.ruta = destino
        monkeypatch.setattr(modulo_aplicacion, "QFileDialog", _DialogoFalso)

        def generar_espia(resultado, ruta):
            hilos["escritura"] = threading.get_ident()
            Path(ruta).write_bytes(b"%PDF-1.4\n")
            return Path(ruta)

        monkeypatch.setattr(modulo_aplicacion, "generar_pdf_apu", generar_espia)

        ventana.accion_apu_pdf.trigger()

        hilo = ventana._hilo_fondo
        assert hilo is not None
        assert hilo.wait(10000)

        assert "calculo" in hilos
        assert "escritura" in hilos
        # El recálculo (widgets) se hizo en el hilo de la GUI.
        assert hilos["calculo"] == threading.get_ident()
        # La generación del archivo se hizo en el hilo de trabajo.
        assert hilos["escritura"] != threading.get_ident()
        assert destino.exists()
    finally:
        motor.dispose()
