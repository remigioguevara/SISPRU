"""Vistas del módulo de presupuesto: configuración, árbol jerárquico y desglose.

Se separaron del controlador para que `modulo_presupuesto.py` se ocupe del estado y
las acciones, no del dibujo de cada fila. El comportamiento es idéntico: mismos
encabezados, mismo formato y mismos datos de rol.
"""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHeaderView,
    QTableWidget,
    QTableWidgetItem,
    QTreeWidget,
    QTreeWidgetItem,
)

from src.nucleo.etiquetas import etiqueta_grupo
from src.nucleo.presupuesto import CapituloCalculado, RecursoConsolidado


def configurar_vistas_presupuesto(arbol: QTreeWidget, tabla: QTableWidget) -> None:
    """Aplica encabezados, anchos y modo de edición a las dos vistas."""
    arbol.setColumnCount(7)
    arbol.setHeaderLabels(
        [
            "Código",
            "Descripción",
            "Unidad",
            "Cantidad",
            "Costo Directo (USD)",
            "Precio Unit. (USD)",
            "Subtotal (USD)",
        ]
    )
    arbol.header().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

    tabla.setColumnCount(8)
    tabla.setHorizontalHeaderLabels(
        [
            "Grupo",
            "Código",
            "Descripción del Recurso",
            "Unidad",
            "Cantidad Total",
            "Tarifa Prom. (USD)",
            "Costo Total (USD)",
            "Incidencia (%)",
        ]
    )
    tabla.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
    tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)


def poblar_arbol_capitulos(
    arbol: QTreeWidget, capitulos: list[CapituloCalculado]
) -> None:
    """Vacía y vuelve a dibujar el árbol completo, expandido."""
    arbol.clear()
    for indice, capitulo in enumerate(capitulos):
        _poblar_nodo_capitulo(capitulo, arbol, indice)
    arbol.expandAll()


def _poblar_nodo_capitulo(
    cap: CapituloCalculado,
    padre: QTreeWidget | QTreeWidgetItem,
    idx_raiz: int | None = None,
) -> None:
    nodo = QTreeWidgetItem(
        padre,
        [
            cap.codigo,
            cap.descripcion,
            "",
            "",
            f"{cap.total_directo:.2f}",
            "",
            f"{cap.total_presupuesto:.2f}",
        ],
    )
    if idx_raiz is not None:
        nodo.setData(0, Qt.ItemDataRole.UserRole, ("CAP_RAIZ", idx_raiz))
    fuente = nodo.font(0)
    fuente.setBold(True)
    for columna in range(7):
        nodo.setFont(columna, fuente)

    for idx_item, item in enumerate(cap.items):
        nodo_item = QTreeWidgetItem(
            nodo,
            [
                item.codigo,
                item.descripcion,
                item.unidad,
                f"{item.cantidad:.2f}",
                f"{item.costo_directo_unitario:.2f}",
                f"{item.precio_unitario:.2f}",
                f"{item.subtotal_total:.2f}",
            ],
        )
        if idx_raiz is not None:
            nodo_item.setData(
                0, Qt.ItemDataRole.UserRole, ("ITEM_RAIZ", idx_raiz, idx_item)
            )
            nodo_item.setFlags(
                nodo_item.flags() | Qt.ItemFlag.ItemIsEditable
            )

    for subcapitulo in cap.subcapitulos:
        _poblar_nodo_capitulo(subcapitulo, nodo, idx_raiz=None)


def poblar_tabla_desglose(
    tabla: QTableWidget,
    recursos: list[RecursoConsolidado],
    filtro: str = "TODOS",
) -> None:
    """Dibuja el desglose consolidado aplicando el filtro de grupo."""
    filas = [
        recurso for recurso in recursos if filtro == "TODOS" or recurso.grupo == filtro
    ]
    tabla.setRowCount(len(filas))
    for indice, recurso in enumerate(filas):
        tabla.setItem(indice, 0, QTableWidgetItem(etiqueta_grupo(recurso.grupo)))
        tabla.setItem(indice, 1, QTableWidgetItem(recurso.codigo_recurso))
        tabla.setItem(indice, 2, QTableWidgetItem(recurso.descripcion))
        tabla.setItem(indice, 3, QTableWidgetItem(recurso.unidad))
        tabla.setItem(
            indice, 4, QTableWidgetItem(f"{recurso.cantidad_total:.4f}")
        )
        tabla.setItem(
            indice, 5, QTableWidgetItem(f"{recurso.tarifa_promedio:.4f}")
        )
        tabla.setItem(indice, 6, QTableWidgetItem(f"{recurso.costo_total:.2f}"))
        tabla.setItem(
            indice, 7, QTableWidgetItem(f"{recurso.incidencia_porcentual:.2f}%")
        )
