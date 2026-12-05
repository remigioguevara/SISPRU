"""Marcado visual de celdas inválidas, sin diálogos modales.

Una celda con error se pinta en rojo claro y explica el motivo en su tooltip. Al
corregirla, el color y el tooltip desaparecen. Nunca bloquea la edición.
"""

from __future__ import annotations

from PySide6.QtGui import QColor
from PySide6.QtWidgets import QTableWidgetItem, QTreeWidgetItem

COLOR_INVALIDO = QColor("#FEE2E2")
COLOR_VALIDO = QColor(0, 0, 0, 0)


def _aplicar(item, columna: int | None, valida: bool, motivo: str) -> None:
    color = COLOR_VALIDO if valida else COLOR_INVALIDO
    if columna is None:
        item.setBackground(color)
    else:
        item.setBackground(columna, color)
        item.setToolTip(columna, "" if valida else motivo)
        return
    item.setToolTip("" if valida else motivo)


def marcar_celda_tabla(item: QTableWidgetItem | None, valida: bool, motivo: str) -> None:
    """Marca o limpia una celda de ``QTableWidget``."""
    if item is None:
        return
    _aplicar(item, None, valida, motivo)


def marcar_celda_arbol(
    item: QTreeWidgetItem | None, columna: int, valida: bool, motivo: str
) -> None:
    """Marca o limpia una celda de ``QTreeWidget``."""
    if item is None:
        return
    _aplicar(item, columna, valida, motivo)


def motivo_decimal(texto: str) -> str | None:
    """Devuelve el motivo si el texto no es un decimal válido, o ``None``.

    Acepta coma decimal y exige valores no negativos.
    """
    limpio = texto.strip().replace(",", ".")
    if not limpio:
        return "Escriba un número; no puede quedar vacío."
    try:
        from decimal import Decimal, InvalidOperation

        valor = Decimal(limpio)
    except (InvalidOperation, ValueError):
        return "Escriba un número válido (use punto decimal)."
    if valor < 0:
        return "El valor no puede ser negativo."
    return None
