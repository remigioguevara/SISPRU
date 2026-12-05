"""Módulo PySide6 para gestión multi-proyecto de obras y ofertas."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QDoubleSpinBox,
    QFormLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
from sqlalchemy import Engine

from src.datos.repositorios import (
    ResumenProyecto,
    duplicar_proyecto,
    eliminar_proyecto,
    guardar_proyecto,
    listar_disciplinas,
    listar_proyectos,
)
from src.nucleo.reajuste import calcular_fecha_base_b0
from src.ui.cargador_ui import cargar_ui_en_widget


class ModuloProyectosWidget(QWidget):
    """Gestor multi-proyecto: crear, editar, duplicar, eliminar y activar proyectos."""

    cerrado = Signal()
    proyecto_activado = Signal(int, str)

    def __init__(self, motor: Engine, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._motor = motor
        self._proyectos: list[ResumenProyecto] = []
        self._proyecto_editando_id: int | None = None

        self._ui = cargar_ui_en_widget("modulo_proyectos.ui", self)

        self.tabla: QTableWidget = self._ui.findChild(QTableWidget, "tabla_proyectos")
        self.btn_nuevo: QPushButton = self._ui.findChild(QPushButton, "btn_nuevo_proyecto")
        self.btn_guardar: QPushButton = self._ui.findChild(QPushButton, "btn_guardar_proyecto")
        self.btn_duplicar: QPushButton = self._ui.findChild(QPushButton, "btn_duplicar_proyecto")
        self.btn_eliminar: QPushButton = self._ui.findChild(QPushButton, "btn_eliminar_proyecto")
        self.btn_activar: QPushButton = self._ui.findChild(QPushButton, "btn_activar_proyecto")

        self.entrada_identificador: QLineEdit = self._ui.findChild(
            QLineEdit, "entrada_identificador_proy"
        )
        self.entrada_numero: QLineEdit = self._ui.findChild(QLineEdit, "entrada_numero_proy")
        self.entrada_nombre: QLineEdit = self._ui.findChild(QLineEdit, "entrada_nombre_proy")
        self.entrada_ubicacion: QLineEdit = self._ui.findChild(QLineEdit, "entrada_ubicacion_proy")
        self.entrada_contratista: QLineEdit = self._ui.findChild(
            QLineEdit, "entrada_contratista_proy"
        )
        self.entrada_fiscalizador: QLineEdit = self._ui.findChild(
            QLineEdit, "entrada_fiscalizador_proy"
        )
        self.combo_estado: QComboBox = self._ui.findChild(QComboBox, "combo_estado_proy")
        self.spin_indirectos: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_indirectos_proy"
        )
        self.entrada_cpc: QLineEdit = self._ui.findChild(QLineEdit, "entrada_cpc_proy")
        self.combo_procedimiento: QComboBox = self._ui.findChild(
            QComboBox, "combo_procedimiento_proy"
        )
        self.fecha_cierre: QDateEdit = self._ui.findChild(QDateEdit, "fecha_cierre_proy")
        self.lbl_fecha_b0: QLabel = self._ui.findChild(QLabel, "lbl_fecha_b0_proy")
        self.spin_vae: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_vae_proy")
        self.chk_renuncia_reajuste: QCheckBox = self._ui.findChild(
            QCheckBox, "chk_renuncia_reajuste_proy"
        )
        self.lbl_estado: QLabel = self._ui.findChild(QLabel, "lbl_estado_proyectos")

        self._insertar_combo_disciplina()

        self.fecha_cierre.setDate(QDate.currentDate())
        self._actualizar_etiqueta_b0()

        self._configurar_tabla()
        self._conectar_senales()
        self.recargar()

    def _insertar_combo_disciplina(self) -> None:
        """Añade el selector jerárquico de disciplina al formulario del proyecto."""
        self.combo_disciplina = QComboBox(self)
        self._cargar_disciplinas()
        formulario = self._ui.findChild(QFormLayout, "form_proyecto")
        if formulario is not None:
            formulario.addRow("Disciplina:", self.combo_disciplina)

    def _cargar_disciplinas(self) -> None:
        self.combo_disciplina.clear()
        for codigo, nombre, _padre in listar_disciplinas(self._motor):
            sangria = "    " * codigo.count(".")
            self.combo_disciplina.addItem(f"{sangria}{nombre}", codigo)

    def _configurar_tabla(self) -> None:
        self.tabla.setColumnCount(5)
        self.tabla.setHorizontalHeaderLabels(
            ["Identificador", "Nombre de Obra", "Ubicación", "Estado", "Indirectos (%)"]
        )
        self.tabla.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.tabla.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

    def _conectar_senales(self) -> None:
        self.tabla.itemSelectionChanged.connect(self._al_seleccionar_fila)
        self.tabla.cellDoubleClicked.connect(lambda _r, _c: self.activar_seleccionado())
        self.btn_nuevo.clicked.connect(self._preparar_nuevo)
        self.btn_guardar.clicked.connect(self.guardar_actual)
        self.btn_duplicar.clicked.connect(self.duplicar_seleccionado)
        self.btn_eliminar.clicked.connect(self.eliminar_seleccionado)
        self.btn_activar.clicked.connect(self.activar_seleccionado)
        self.fecha_cierre.dateChanged.connect(self._actualizar_etiqueta_b0)

    def _actualizar_etiqueta_b0(self) -> None:
        qd = self.fecha_cierre.date()
        f_cierre = date(qd.year(), qd.month(), qd.day())
        f_b0 = calcular_fecha_base_b0(f_cierre)
        self.lbl_fecha_b0.setText(f"{f_b0.isoformat()} (RGLOSNCP Art. 382)")

    def recargar(self) -> None:
        """Recarga la lista de proyectos desde SQLite."""
        self._proyectos = listar_proyectos(self._motor)
        self.tabla.setRowCount(len(self._proyectos))
        for idx, p in enumerate(self._proyectos):
            item_id = QTableWidgetItem(p.identificador)
            item_id.setData(256, p.id)
            self.tabla.setItem(idx, 0, item_id)
            self.tabla.setItem(idx, 1, QTableWidgetItem(p.nombre))
            self.tabla.setItem(idx, 2, QTableWidgetItem(p.ubicacion))
            self.tabla.setItem(idx, 3, QTableWidgetItem(p.estado))
            self.tabla.setItem(idx, 4, QTableWidgetItem(f"{p.porcentaje_indirectos:.2f}"))
        if self._proyectos and self.tabla.currentRow() < 0:
            self.tabla.selectRow(0)

    def _al_seleccionar_fila(self) -> None:
        fila = self.tabla.currentRow()
        if fila < 0 or fila >= len(self._proyectos):
            return
        p = self._proyectos[fila]
        self._proyecto_editando_id = p.id
        self.entrada_identificador.setText(p.identificador)
        self.entrada_numero.setText(p.numero)
        self.entrada_nombre.setText(p.nombre)
        self.entrada_ubicacion.setText(p.ubicacion)
        self.entrada_contratista.setText(p.contratista)
        self.entrada_fiscalizador.setText(p.fiscalizador)
        self.combo_estado.setCurrentText(p.estado)
        posicion = self.combo_disciplina.findData(p.disciplina)
        self.combo_disciplina.setCurrentIndex(posicion if posicion >= 0 else 0)
        self.spin_indirectos.setValue(float(p.porcentaje_indirectos))
        self.entrada_cpc.setText(p.codigo_cpc)
        self.combo_procedimiento.setCurrentText(p.tipo_procedimiento)
        if p.fecha_cierre_oferta is not None:
            self.fecha_cierre.setDate(
                QDate(
                    p.fecha_cierre_oferta.year,
                    p.fecha_cierre_oferta.month,
                    p.fecha_cierre_oferta.day,
                )
            )
        self._actualizar_etiqueta_b0()
        self.spin_vae.setValue(float(p.porcentaje_vae_meta))
        self.chk_renuncia_reajuste.setChecked(p.renuncia_reajuste)

    def _preparar_nuevo(self) -> None:
        self._proyecto_editando_id = None
        siguiente = len(self._proyectos) + 1
        self.entrada_identificador.setText(f"PROY-{siguiente:03d}")
        self.entrada_numero.setText(f"{siguiente:03d}")
        self.entrada_nombre.setText(f"Nuevo Proyecto de Obra #{siguiente}")
        self.entrada_ubicacion.clear()
        self.entrada_contratista.clear()
        self.entrada_fiscalizador.clear()
        self.combo_estado.setCurrentText("EN OFERTA")
        posicion = self.combo_disciplina.findData("CIVIL")
        self.combo_disciplina.setCurrentIndex(posicion if posicion >= 0 else 0)
        self.spin_indirectos.setValue(20.0)
        self.entrada_cpc.clear()
        self.combo_procedimiento.setCurrentText("LICITACION_OBRA")
        self.fecha_cierre.setDate(QDate.currentDate())
        self.spin_vae.setValue(0.0)
        self.chk_renuncia_reajuste.setChecked(False)
        self.entrada_nombre.setFocus()

    def guardar_actual(self) -> int | None:
        """Guarda o crea el proyecto con los datos del formulario."""
        ident = self.entrada_identificador.text().strip()
        nombre = self.entrada_nombre.text().strip()
        if not ident or not nombre:
            QMessageBox.warning(
                self, "Datos incompletos", "Ingrese al menos Identificador y Nombre de Obra."
            )
            return None
        qd = self.fecha_cierre.date()
        f_cierre = date(qd.year(), qd.month(), qd.day())
        proc = self.combo_procedimiento.currentText()
        regimen = "OBRA_PRIVADA" if proc == "OBRA_PRIVADA" else "OBRA_PUBLICA"

        proy_id = guardar_proyecto(
            self._motor,
            identificador=ident,
            nombre=nombre,
            numero=self.entrada_numero.text(),
            ubicacion=self.entrada_ubicacion.text(),
            contratista=self.entrada_contratista.text(),
            fiscalizador=self.entrada_fiscalizador.text(),
            estado=self.combo_estado.currentText(),
            disciplina=self.combo_disciplina.currentData() or "CIVIL",
            porcentaje_indirectos=Decimal(f"{self.spin_indirectos.value():.4f}"),
            proyecto_id=self._proyecto_editando_id,
            codigo_cpc=self.entrada_cpc.text(),
            regimen=regimen,
            tipo_procedimiento=proc,
            fecha_cierre_oferta=f_cierre,
            porcentaje_vae_meta=Decimal(f"{self.spin_vae.value():.4f}"),
            renuncia_reajuste=self.chk_renuncia_reajuste.isChecked(),
        )
        self._proyecto_editando_id = proy_id
        self.recargar()
        self.lbl_estado.setText(f"Proyecto guardado: {ident} — {nombre}")
        return proy_id

    def duplicar_seleccionado(self) -> int | None:
        """Clona el proyecto seleccionado junto con su presupuesto."""
        fila = self.tabla.currentRow()
        if fila < 0 or fila >= len(self._proyectos):
            return None
        orig = self._proyectos[fila]
        nuevo_ident = f"{orig.identificador}-COPIA-{len(self._proyectos) + 1}"
        nuevo_id = duplicar_proyecto(
            self._motor, orig.id, nuevo_ident, f"{orig.nombre} (Copia)"
        )
        self.recargar()
        self.lbl_estado.setText(f"Proyecto duplicado: {nuevo_ident}")
        return nuevo_id

    def eliminar_seleccionado(self) -> None:
        """Elimina el proyecto seleccionado si queda al menos otro proyecto."""
        if len(self._proyectos) <= 1:
            QMessageBox.information(
                self, "Protección", "Debe existir al menos un proyecto en la base de datos."
            )
            return
        fila = self.tabla.currentRow()
        if fila < 0 or fila >= len(self._proyectos):
            return
        proy = self._proyectos[fila]
        eliminar_proyecto(self._motor, proy.id)
        self._proyecto_editando_id = None
        self.recargar()
        self.lbl_estado.setText(f"Proyecto eliminado: {proy.identificador}")

    def activar_seleccionado(self) -> None:
        """Emite ``proyecto_activado`` para abrir el proyecto seleccionado en toda la aplicación."""
        fila = self.tabla.currentRow()
        if fila < 0 or fila >= len(self._proyectos):
            return
        proy = self._proyectos[fila]
        self.lbl_estado.setText(f"Proyecto activo: {proy.identificador} — {proy.nombre}")
        self.proyecto_activado.emit(proy.id, proy.nombre)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
