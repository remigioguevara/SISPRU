"""Módulo PySide6 para Base de Precios Maestra: Catálogo de Recursos y Biblioteca de APUs."""

from __future__ import annotations

from decimal import Decimal

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
from sqlalchemy import Engine
from sqlalchemy.exc import IntegrityError

from src.datos.repositorios import (
    ResumenApu,
    ResumenRecurso,
    asignar_disciplinas_apu,
    crear_base_precios,
    disciplinas_de_apu,
    eliminar_apu,
    eliminar_recurso,
    guardar_recurso,
    listar_apus_por_disciplina,
    listar_bases_precios,
    listar_disciplinas,
    listar_recursos,
    recalcular_base_precios,
)
from src.nucleo.etiquetas import GRUPOS, etiqueta_grupo
from src.ui.cargador_ui import cargar_ui_en_widget
from src.ui.modulos.dialogo_disciplinas import DialogoDisciplinas


class ModuloBasePreciosWidget(QWidget):
    """Gestión de Bases de Precios, Catálogo de Recursos, Biblioteca de APUs y Recálculo Masivo."""

    cerrado = Signal()
    apu_seleccionado = Signal(int)

    def __init__(self, motor: Engine, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._motor = motor
        self._bases: list[tuple[int, str, str]] = []
        self._recursos: list[ResumenRecurso] = []
        self._apus: list[ResumenApu] = []

        self._ui = cargar_ui_en_widget("modulo_base_precios.ui", self)

        self.combo_bases: QComboBox = self._ui.findChild(QComboBox, "combo_base_precios")
        self.btn_nueva_base: QPushButton = self._ui.findChild(QPushButton, "btn_nueva_base")
        self.btn_recalcular_base: QPushButton = self._ui.findChild(
            QPushButton, "btn_recalcular_base"
        )
        self.lbl_estado: QLabel = self._ui.findChild(QLabel, "lbl_estado_base")

        # Subpestaña Recursos
        self.combo_filtro_grupo: QComboBox = self._ui.findChild(
            QComboBox, "combo_filtro_grupo_rec"
        )
        self.entrada_buscar_rec: QLineEdit = self._ui.findChild(
            QLineEdit, "entrada_buscar_recurso"
        )
        self.tabla_recursos: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_recursos_catalogo"
        )
        self.combo_tipo_rec: QComboBox = self._ui.findChild(QComboBox, "combo_tipo_rec")
        self.entrada_cod_rec: QLineEdit = self._ui.findChild(QLineEdit, "entrada_codigo_rec")
        self.entrada_desc_rec: QLineEdit = self._ui.findChild(QLineEdit, "entrada_desc_rec")
        self.entrada_und_rec: QLineEdit = self._ui.findChild(QLineEdit, "entrada_unidad_rec")
        self.spin_precio_rec: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_precio_rec"
        )
        self.btn_guardar_rec: QPushButton = self._ui.findChild(
            QPushButton, "btn_guardar_recurso"
        )
        self.btn_eliminar_rec: QPushButton = self._ui.findChild(
            QPushButton, "btn_eliminar_recurso"
        )

        # Subpestaña Biblioteca APUs
        self.entrada_buscar_apu: QLineEdit = self._ui.findChild(
            QLineEdit, "entrada_buscar_apu_bib"
        )
        self.btn_abrir_apu: QPushButton = self._ui.findChild(QPushButton, "btn_abrir_apu_editor")
        self.btn_eliminar_apu: QPushButton = self._ui.findChild(
            QPushButton, "btn_eliminar_apu_bib"
        )
        self.tabla_apus: QTableWidget = self._ui.findChild(QTableWidget, "tabla_biblioteca_apus")

        self._insertar_filtro_disciplina()
        self._configurar_combos_grupo()
        self._configurar_tablas()
        self._conectar_senales()
        self.recargar_bases()

    def _insertar_filtro_disciplina(self) -> None:
        """Añade el filtro por disciplina y el botón de etiquetado sobre la biblioteca."""
        self.combo_disciplina = QComboBox(self)
        self.combo_disciplina.addItem("Todas las disciplinas", "")
        for codigo, nombre, _padre in listar_disciplinas(self._motor):
            sangria = "    " * codigo.count(".")
            self.combo_disciplina.addItem(f"{sangria}{nombre}", codigo)
        self.btn_disciplinas = QPushButton("Etiquetar disciplinas", self)

        contenedor = QWidget(self)
        fila = QHBoxLayout(contenedor)
        fila.addWidget(QLabel("Disciplina:"))
        fila.addWidget(self.combo_disciplina)
        fila.addWidget(self.btn_disciplinas)
        fila.addStretch()

        padre_tabla = self.tabla_apus.parentWidget()
        diseno_tabla = padre_tabla.layout() if padre_tabla is not None else None
        if diseno_tabla is not None:
            indice = diseno_tabla.indexOf(self.tabla_apus)
            if indice >= 0:
                diseno_tabla.insertWidget(indice, contenedor)
            else:
                diseno_tabla.addWidget(contenedor)

    def _configurar_combos_grupo(self) -> None:
        """Muestra etiquetas legibles y conserva el código del grupo como dato."""
        self.combo_filtro_grupo.clear()
        self.combo_filtro_grupo.addItem("Todos", "")
        for codigo in GRUPOS:
            self.combo_filtro_grupo.addItem(etiqueta_grupo(codigo), codigo)
        self.combo_tipo_rec.clear()
        for codigo in GRUPOS:
            self.combo_tipo_rec.addItem(etiqueta_grupo(codigo), codigo)

    def _configurar_tablas(self) -> None:
        self.tabla_recursos.setColumnCount(5)
        self.tabla_recursos.setHorizontalHeaderLabels(
            ["Grupo", "Código", "Descripción", "Unidad", "Precio Base (USD)"]
        )
        self.tabla_recursos.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.Stretch
        )
        self.tabla_recursos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        self.tabla_apus.setColumnCount(5)
        self.tabla_apus.setHorizontalHeaderLabels(
            ["Código", "Descripción del Rubro", "Unidad", "Componentes", "Costo Directo (USD)"]
        )
        self.tabla_apus.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.tabla_apus.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

    def _conectar_senales(self) -> None:
        self.combo_bases.currentIndexChanged.connect(self.recargar_contenido_base)
        self.btn_nueva_base.clicked.connect(self._crear_nueva_base_dialogo)
        self.btn_recalcular_base.clicked.connect(self.recalcular_toda_la_base)

        self.combo_filtro_grupo.currentTextChanged.connect(self.recargar_recursos)
        self.entrada_buscar_rec.textChanged.connect(self.recargar_recursos)
        self.tabla_recursos.itemSelectionChanged.connect(self._al_seleccionar_recurso)
        self.btn_guardar_rec.clicked.connect(self.guardar_recurso_actual)
        self.btn_eliminar_rec.clicked.connect(self.eliminar_recurso_actual)

        self.entrada_buscar_apu.textChanged.connect(self.recargar_apus)
        self.combo_disciplina.currentIndexChanged.connect(self.recargar_apus)
        self.btn_disciplinas.clicked.connect(self._etiquetar_disciplinas)
        self.btn_abrir_apu.clicked.connect(self.abrir_apu_seleccionado)
        self.tabla_apus.cellDoubleClicked.connect(lambda _r, _c: self.abrir_apu_seleccionado())
        self.btn_eliminar_apu.clicked.connect(self.eliminar_apu_seleccionado)

    @property
    def base_activa_id(self) -> int:
        idx = self.combo_bases.currentIndex()
        if 0 <= idx < len(self._bases):
            return self._bases[idx][0]
        return self._bases[0][0]

    def recargar_bases(self) -> None:
        """Carga las bases de precios disponibles en el selector superior."""
        self._bases = listar_bases_precios(self._motor)
        self.combo_bases.blockSignals(True)
        self.combo_bases.clear()
        for _id, cod, nom in self._bases:
            self.combo_bases.addItem(f"{cod} — {nom}")
        self.combo_bases.blockSignals(False)
        self.recargar_contenido_base()

    def recargar_contenido_base(self) -> None:
        self.recargar_recursos()
        self.recargar_apus()

    def recargar_recursos(self) -> None:
        if not self._bases:
            return
        self._recursos = listar_recursos(
            self._motor,
            self.base_activa_id,
            tipo=self.combo_filtro_grupo.currentData() or "",
            filtro=self.entrada_buscar_rec.text(),
        )
        self.tabla_recursos.setRowCount(len(self._recursos))
        for i, r in enumerate(self._recursos):
            self.tabla_recursos.setItem(i, 0, QTableWidgetItem(etiqueta_grupo(r.tipo)))
            self.tabla_recursos.setItem(i, 1, QTableWidgetItem(r.codigo))
            self.tabla_recursos.setItem(i, 2, QTableWidgetItem(r.descripcion))
            self.tabla_recursos.setItem(i, 3, QTableWidgetItem(r.unidad))
            self.tabla_recursos.setItem(i, 4, QTableWidgetItem(f"{r.precio_base:.4f}"))

    def recargar_apus(self) -> None:
        if not self._bases:
            return
        self._apus = listar_apus_por_disciplina(
            self._motor,
            self.base_activa_id,
            self.combo_disciplina.currentData() or None,
            filtro=self.entrada_buscar_apu.text(),
        )
        self.tabla_apus.setRowCount(len(self._apus))
        for i, a in enumerate(self._apus):
            self.tabla_apus.setItem(i, 0, QTableWidgetItem(a.codigo))
            self.tabla_apus.setItem(i, 1, QTableWidgetItem(a.descripcion))
            self.tabla_apus.setItem(i, 2, QTableWidgetItem(a.unidad))
            self.tabla_apus.setItem(i, 3, QTableWidgetItem(str(a.num_componentes)))
            self.tabla_apus.setItem(i, 4, QTableWidgetItem(f"{a.costo_directo:.4f}"))
        self.lbl_estado.setText(
            f"Base activa: {len(self._recursos)} recursos | {len(self._apus)} APUs registrados."
        )

    def _etiquetar_disciplinas(self) -> None:
        """Abre el diálogo para etiquetar el rubro seleccionado."""
        fila = self.tabla_apus.currentRow()
        if fila < 0 or fila >= len(self._apus):
            QMessageBox.information(
                self, "Sin selección", "Seleccione un rubro de la biblioteca."
            )
            return
        apu = self._apus[fila]
        dialogo = DialogoDisciplinas(
            self,
            listar_disciplinas(self._motor),
            disciplinas_de_apu(self._motor, apu.id),
        )
        if not dialogo.exec():
            return
        asignar_disciplinas_apu(self._motor, apu.id, dialogo.seleccionadas())
        self.recargar_apus()

    def _al_seleccionar_recurso(self) -> None:
        fila = self.tabla_recursos.currentRow()
        if fila < 0 or fila >= len(self._recursos):
            return
        r = self._recursos[fila]
        indice_tipo = self.combo_tipo_rec.findData(r.tipo)
        self.combo_tipo_rec.setCurrentIndex(indice_tipo if indice_tipo >= 0 else 0)
        self.entrada_cod_rec.setText(r.codigo)
        self.entrada_desc_rec.setText(r.descripcion)
        self.entrada_und_rec.setText(r.unidad)
        self.spin_precio_rec.setValue(float(r.precio_base))

    def guardar_recurso_actual(self) -> int | None:
        cod = self.entrada_cod_rec.text().strip()
        desc = self.entrada_desc_rec.text().strip()
        if not cod or not desc:
            QMessageBox.warning(
                self, "Datos incompletos", "Ingrese código y descripción del recurso."
            )
            return None
        rec_id = guardar_recurso(
            self._motor,
            self.base_activa_id,
            self.combo_tipo_rec.currentData() or "MAT",
            cod,
            desc,
            self.entrada_und_rec.text().strip() or "u",
            Decimal(f"{self.spin_precio_rec.value():.4f}"),
        )
        self.recargar_recursos()
        self.lbl_estado.setText(f"Recurso '{cod}' guardado en la base activa.")
        return rec_id

    def eliminar_recurso_actual(self) -> None:
        fila = self.tabla_recursos.currentRow()
        if fila < 0 or fila >= len(self._recursos):
            return
        rec = self._recursos[fila]
        try:
            eliminar_recurso(self._motor, rec.id)
            self.recargar_recursos()
            self.lbl_estado.setText(f"Recurso '{rec.codigo}' eliminado.")
        except IntegrityError:
            QMessageBox.warning(
                self,
                "Recurso en uso",
                f"No se puede eliminar '{rec.codigo}' porque está siendo utilizado por uno o más APUs.",
            )

    def _crear_nueva_base_dialogo(self) -> None:
        nombre, ok = QInputDialog.getText(
            self, "Nueva Base de Precios", "Nombre de la nueva base (ej. Base Civil 2026):"
        )
        if not ok or not nombre.strip():
            return
        codigo = f"BASE-{len(self._bases) + 1:02d}"
        crear_base_precios(self._motor, codigo, nombre.strip())
        self.recargar_bases()
        self.combo_bases.setCurrentIndex(len(self._bases) - 1)

    def recalcular_toda_la_base(self) -> int:
        actualizados = recalcular_base_precios(self._motor, self.base_activa_id)
        self.recargar_apus()
        self.lbl_estado.setText(
            f"Recálculo masivo completado: {actualizados} APUs actualizados con tarifas vigentes."
        )
        return actualizados

    def abrir_apu_seleccionado(self) -> None:
        fila = self.tabla_apus.currentRow()
        if fila < 0 or fila >= len(self._apus):
            return
        self.apu_seleccionado.emit(self._apus[fila].id)

    def eliminar_apu_seleccionado(self) -> None:
        fila = self.tabla_apus.currentRow()
        if fila < 0 or fila >= len(self._apus):
            return
        apu = self._apus[fila]
        eliminar_apu(self._motor, apu.id)
        self.recargar_apus()
        self.lbl_estado.setText(f"APU '{apu.codigo}' eliminado de la base.")

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
