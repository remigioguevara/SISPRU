"""Paleta de comandos (Ctrl+K): una sola entrada para todas las acciones.

El diálogo filtra por texto mientras se escribe y ejecuta la acción elegida. No
conoce la ventana: recibe una lista de comandos ya construida, lo que lo hace
probable en aislamiento.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)


@dataclass(frozen=True)
class Comando:
    """Acción invocable desde la paleta."""

    etiqueta: str
    categoria: str
    atajo: str
    accion: Callable[[], None]


class DialogoPaletaComandos(QDialog):
    """Buscador de comandos con filtrado incremental."""

    def __init__(self, padre: QWidget | None, comandos: list[Comando]) -> None:
        super().__init__(padre)
        self.setWindowTitle("Paleta de comandos")
        self.resize(560, 420)
        self._comandos = comandos
        self._seleccionado: Comando | None = None

        diseño = QVBoxLayout(self)
        self.entrada = QLineEdit(self)
        self.entrada.setPlaceholderText(
            "Escriba un comando: guardar, PDF, importar, ir a…"
        )
        self.entrada.setClearButtonEnabled(True)
        diseño.addWidget(self.entrada)

        self.lista = QListWidget(self)
        diseño.addWidget(self.lista)

        self.entrada.textChanged.connect(self._refrescar)
        self.entrada.returnPressed.connect(self._ejecutar)
        self.lista.itemActivated.connect(lambda _item: self._ejecutar())

        self._refrescar("")
        self.entrada.setFocus()

    def _refrescar(self, texto: str) -> None:
        """Filtra por todas las palabras escritas, en etiqueta o categoría."""
        terminos = [termino for termino in texto.lower().split() if termino]
        self.lista.clear()
        for indice, comando in enumerate(self._comandos):
            contenido = f"{comando.categoria} {comando.etiqueta} {comando.atajo}".lower()
            if all(termino in contenido for termino in terminos):
                sufijo = f"    ({comando.atajo})" if comando.atajo else ""
                item = QListWidgetItem(f"{comando.categoria} · {comando.etiqueta}{sufijo}")
                item.setData(Qt.ItemDataRole.UserRole, indice)
                self.lista.addItem(item)
        if self.lista.count():
            self.lista.setCurrentRow(0)

    def _ejecutar(self) -> None:
        item = self.lista.currentItem()
        if item is None:
            return
        self._seleccionado = self._comandos[int(item.data(Qt.ItemDataRole.UserRole))]
        self.accept()

    def comando_seleccionado(self) -> Comando | None:
        """Comando elegido al aceptar, o ``None`` si se canceló."""
        return self._seleccionado

    def comandos_visibles(self) -> list[str]:
        """Etiquetas mostradas con el filtro actual (para pruebas y depuración)."""
        return [self.lista.item(i).text() for i in range(self.lista.count())]
