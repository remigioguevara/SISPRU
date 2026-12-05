"""Diálogo para etiquetar un rubro con una o varias disciplinas."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QVBoxLayout,
    QWidget,
)


class DialogoDisciplinas(QDialog):
    """Lista con casillas de las disciplinas; sin marcas, el rubro es común."""

    def __init__(
        self,
        padre: QWidget | None,
        disciplinas: list[tuple[str, str, str | None]],
        seleccionadas: list[str],
    ) -> None:
        super().__init__(padre)
        self.setWindowTitle("Disciplinas del rubro")
        self.resize(460, 380)

        diseño = QVBoxLayout(self)
        diseño.addWidget(
            QLabel(
                "Marque las disciplinas que usan este rubro. "
                "Si no marca ninguna, será común a todas."
            )
        )
        self.lista = QListWidget(self)
        for codigo, nombre, _padre in disciplinas:
            item = QListWidgetItem("    " * codigo.count(".") + nombre)
            item.setData(Qt.ItemDataRole.UserRole, codigo)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(
                Qt.CheckState.Checked
                if codigo in seleccionadas
                else Qt.CheckState.Unchecked
            )
            self.lista.addItem(item)
        diseño.addWidget(self.lista)

        botones = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel,
            parent=self,
        )
        botones.accepted.connect(self.accept)
        botones.rejected.connect(self.reject)
        diseño.addWidget(botones)

    def seleccionadas(self) -> list[str]:
        """Códigos marcados por el usuario."""
        return [
            str(item.data(Qt.ItemDataRole.UserRole))
            for indice in range(self.lista.count())
            if (item := self.lista.item(indice)).checkState()
            == Qt.CheckState.Checked
        ]
