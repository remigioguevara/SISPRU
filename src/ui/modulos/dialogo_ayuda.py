"""Diálogo interactivo del Centro de Ayuda y Manual de Usuario de SISPRU."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QLineEdit,
    QPushButton,
    QTextBrowser,
    QTreeWidget,
    QTreeWidgetItem,
)

from src.ui.cargador_ui import cargar_ui_en_widget
from src.ui.modulos.contenido_ayuda import TEMAS_AYUDA, TemaAyuda


class DialogoAyudaSispru(QDialog):
    """Centro de ayuda navegable con árbol temático, buscador y visor HTML."""

    def __init__(self, clave_inicial: str = "introduccion", padre=None) -> None:
        super().__init__(padre)
        self.setWindowTitle("Centro de Ayuda y Manual de Usuario — SISPRU")
        self.resize(1020, 680)

        self._mapa_html: dict[str, str] = {}
        self._mapa_items: dict[str, QTreeWidgetItem] = {}

        self._ui = cargar_ui_en_widget("dialogo_ayuda.ui", self)

        self.entrada_buscar: QLineEdit = self._ui.findChild(QLineEdit, "entrada_buscar_ayuda")
        self.arbol_temas: QTreeWidget = self._ui.findChild(QTreeWidget, "arbol_temas_ayuda")
        self.visor_contenido: QTextBrowser = self._ui.findChild(
            QTextBrowser, "visor_contenido_ayuda"
        )
        self.btn_cerrar: QPushButton = self._ui.findChild(QPushButton, "btn_cerrar_ayuda")

        self._poblar_arbol()
        self._conectar_senales()
        self.seleccionar_tema(clave_inicial)

    def _poblar_arbol(self) -> None:
        self.arbol_temas.clear()
        for tema in TEMAS_AYUDA:
            self._agregar_nodo(tema, self.arbol_temas)
        self.arbol_temas.expandAll()

    def _agregar_nodo(self, tema: TemaAyuda, padre) -> None:
        nodo = QTreeWidgetItem(padre, [tema.titulo])
        nodo.setData(0, Qt.ItemDataRole.UserRole, tema.clave)
        self._mapa_html[tema.clave] = tema.html
        self._mapa_items[tema.clave] = nodo
        for sub in tema.subtemas:
            self._agregar_nodo(sub, nodo)

    def _conectar_senales(self) -> None:
        self.arbol_temas.currentItemChanged.connect(self._al_cambiar_tema)
        self.entrada_buscar.textChanged.connect(self._filtrar_temas)
        self.btn_cerrar.clicked.connect(self.accept)

    def seleccionar_tema(self, clave: str) -> None:
        """Selecciona y muestra un tema específico por su clave."""
        item = self._mapa_items.get(clave) or self._mapa_items.get("introduccion")
        if item is not None:
            self.arbol_temas.setCurrentItem(item)
            self._mostrar_clave(item.data(0, Qt.ItemDataRole.UserRole))

    def _al_cambiar_tema(self, actual: QTreeWidgetItem | None, _anterior) -> None:
        if actual is None:
            return
        clave = actual.data(0, Qt.ItemDataRole.UserRole)
        if clave:
            self._mostrar_clave(clave)

    def _mostrar_clave(self, clave: str) -> None:
        html = self._mapa_html.get(clave)
        if html:
            self.visor_contenido.setHtml(html)

    def _filtrar_temas(self, texto: str) -> None:
        termino = texto.strip().lower()

        def _aplicar(item: QTreeWidgetItem) -> bool:
            clave = item.data(0, Qt.ItemDataRole.UserRole) or ""
            titulo = item.text(0).lower()
            cuerpo = self._mapa_html.get(clave, "").lower()
            coincide_propio = not termino or termino in titulo or termino in cuerpo

            algun_hijo_visible = False
            for idx in range(item.childCount()):
                if _aplicar(item.child(idx)):
                    algun_hijo_visible = True

            visible = coincide_propio or algun_hijo_visible
            item.setHidden(not visible)
            return visible

        primer_visible: QTreeWidgetItem | None = None
        for idx in range(self.arbol_temas.topLevelItemCount()):
            top = self.arbol_temas.topLevelItem(idx)
            if _aplicar(top) and primer_visible is None:
                primer_visible = top

        if termino and primer_visible is not None:
            self.arbol_temas.setCurrentItem(primer_visible)
