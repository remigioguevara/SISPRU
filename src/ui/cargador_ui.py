"""Utilidad de carga dinámica de archivos .ui (Qt Designer) para PySide6."""

from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QFile, QIODevice, Qt
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import QVBoxLayout, QWidget

DIRECTORIO_DISENOS = Path(__file__).resolve().parent / "disenos"


def cargar_ui_en_widget(nombre_archivo: str, contenedor: QWidget) -> QWidget:
    """Carga un archivo ``.ui`` dentro de ``contenedor`` ocupando todo su layout.

    Permite editar los diseños libremente en Qt Designer sin recompilar código Python.
    """
    ruta_ui = DIRECTORIO_DISENOS / nombre_archivo
    if not ruta_ui.exists():
        raise FileNotFoundError(f"No se encontró el diseño Qt Designer: {ruta_ui}")

    archivo = QFile(str(ruta_ui))
    if not archivo.open(QIODevice.OpenModeFlag.ReadOnly):
        raise OSError(f"No se pudo abrir el archivo .ui: {ruta_ui}")

    try:
        cargador = QUiLoader()
        raiz = cargador.load(archivo, contenedor)
    finally:
        archivo.close()

    if raiz is None:
        raise RuntimeError(f"QUiLoader no pudo instanciar el diseño: {ruta_ui}")

    # Garantizar que el widget cargado se comporte como hijo embebido (no ventana oculta)
    raiz.setWindowFlags(Qt.WindowType.Widget)
    layout = contenedor.layout()
    if layout is None:
        layout = QVBoxLayout(contenedor)
        layout.setContentsMargins(0, 0, 0, 0)
    layout.addWidget(raiz)
    raiz.show()
    return raiz
