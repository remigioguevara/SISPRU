"""Módulo PySide6 para edición y recálculo en tiempo real de Análisis de Precios Unitarios."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from src.nucleo.apu import LineaApuEntrada, ResultadoApu, calcular_apu
from src.nucleo.etiquetas import GRUPOS, etiqueta_grupo
from src.ui.cargador_ui import cargar_ui_en_widget
from src.ui.validacion_visual import marcar_celda_tabla, motivo_decimal


class ModuloApuWidget(QWidget):
    """Editor interactivo de APU conectado al motor de cálculo puro ``src/nucleo/apu.py``."""

    cerrado = Signal()
    apu_recalculado = Signal(object)

    GRUPOS = ("EQ", "MO", "MAT", "TR", "SUB")
    MODOS_REND = ("DIRECTO", "FACTOR", "HORARIO")

    def __init__(self, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._ultimo_resultado: ResultadoApu | None = None
        self._bloqueando_senales = False

        self._ui = cargar_ui_en_widget("modulo_apu.ui", self)

        self.entrada_codigo: QLineEdit = self._ui.findChild(QLineEdit, "entrada_codigo_apu")
        self.entrada_unidad: QLineEdit = self._ui.findChild(QLineEdit, "entrada_unidad_apu")
        self.entrada_descripcion: QLineEdit = self._ui.findChild(QLineEdit, "entrada_descripcion_apu")
        self.spin_indirectos: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_indirectos_apu"
        )
        self.btn_agregar: QPushButton = self._ui.findChild(QPushButton, "btn_agregar_componente")
        self.btn_eliminar: QPushButton = self._ui.findChild(QPushButton, "btn_eliminar_componente")
        self.btn_recalcular: QPushButton = self._ui.findChild(QPushButton, "btn_recalcular_apu")
        self.tabla: QTableWidget = self._ui.findChild(QTableWidget, "tabla_componentes_apu")

        self.lbl_eq: QLabel = self._ui.findChild(QLabel, "lbl_res_eq")
        self.lbl_mo: QLabel = self._ui.findChild(QLabel, "lbl_res_mo")
        self.lbl_mat: QLabel = self._ui.findChild(QLabel, "lbl_res_mat")
        self.lbl_tr: QLabel = self._ui.findChild(QLabel, "lbl_res_tr")
        self.lbl_cd: QLabel = self._ui.findChild(QLabel, "lbl_costo_directo")
        self.lbl_ci: QLabel = self._ui.findChild(QLabel, "lbl_costo_indirecto")
        self.lbl_pu: QLabel = self._ui.findChild(QLabel, "lbl_precio_unitario")

        self._configurar_tabla()
        self._conectar_senales()
        self._cargar_ejemplo_inicial()
        self.recalcular()
        self._datos_de_ejemplo = True

    def _configurar_tabla(self) -> None:
        self.tabla.setColumnCount(9)
        self.tabla.setHorizontalHeaderLabels(
            [
                "Grupo",
                "Código",
                "Descripción",
                "Unidad",
                "Cantidad",
                "Rendimiento",
                "Modo Rend.",
                "Tarifa (USD)",
                "Parcial (USD)",
            ]
        )
        self.tabla.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)

    def _conectar_senales(self) -> None:
        self.btn_agregar.clicked.connect(self._agregar_fila_vacia)
        self.btn_eliminar.clicked.connect(self._eliminar_fila_actual)
        self.btn_recalcular.clicked.connect(self.recalcular)
        self.spin_indirectos.valueChanged.connect(self.recalcular)
        self.tabla.cellChanged.connect(self._al_editar_celda)
        self.tabla.cellChanged.connect(self._marcar_editado)
        self.entrada_codigo.textChanged.connect(self._marcar_editado)
        self.entrada_descripcion.textChanged.connect(self._marcar_editado)
        self.entrada_unidad.textChanged.connect(self._marcar_editado)
        self.spin_indirectos.valueChanged.connect(self._marcar_editado)
        self.btn_agregar.clicked.connect(self._marcar_editado)
        self.btn_eliminar.clicked.connect(self._marcar_editado)

    def _marcar_editado(self, *_args) -> None:
        """Marca que el APU ya no es solo el ejemplo inicial."""
        if getattr(self, "_bloqueando_senales", False):
            return
        self._datos_de_ejemplo = False

    @property
    def datos_de_ejemplo(self) -> bool:
        """Indica si el editor solo contiene el ejemplo inicial."""
        return getattr(self, "_datos_de_ejemplo", False)

    def aceptar_como_real(self) -> None:
        """Marca el contenido actual como dato real para que pueda guardarse."""
        self._datos_de_ejemplo = False

    def _cargar_ejemplo_inicial(self) -> None:
        self._bloqueando_senales = True
        ejemplos = [
            ("EQ", "EQ-01", "Concretera 1 saco", "h", "1.0000", "0.5000", "FACTOR", "6.0000"),
            ("MO", "MO-01", "Albañil", "h", "2.0000", "2.0000", "HORARIO", "4.5000"),
            ("MAT", "MAT-01", "Cemento Portland 50 kg", "saco", "7.0000", "1.0000", "DIRECTO", "8.5000"),
            ("TR", "TR-01", "Transporte de áridos", "m3-km", "5.0000", "1.0000", "DIRECTO", "0.6000"),
        ]
        for fila in ejemplos:
            self._insertar_fila(*fila)
        self._bloqueando_senales = False

    def _insertar_fila(
        self,
        grupo: str,
        codigo: str,
        descripcion: str,
        unidad: str,
        cantidad: str,
        rendimiento: str,
        modo: str,
        tarifa: str,
    ) -> None:
        idx = self.tabla.rowCount()
        self.tabla.insertRow(idx)

        combo_grupo = QComboBox(self.tabla)
        for codigo_grupo in GRUPOS:
            combo_grupo.addItem(etiqueta_grupo(codigo_grupo), codigo_grupo)
        indice_grupo = combo_grupo.findData(grupo)
        combo_grupo.setCurrentIndex(indice_grupo if indice_grupo >= 0 else 0)
        combo_grupo.currentIndexChanged.connect(self.recalcular)
        self.tabla.setCellWidget(idx, 0, combo_grupo)

        self.tabla.setItem(idx, 1, QTableWidgetItem(codigo))
        self.tabla.setItem(idx, 2, QTableWidgetItem(descripcion))
        self.tabla.setItem(idx, 3, QTableWidgetItem(unidad))
        self.tabla.setItem(idx, 4, QTableWidgetItem(cantidad))
        self.tabla.setItem(idx, 5, QTableWidgetItem(rendimiento))

        combo_modo = QComboBox(self.tabla)
        combo_modo.addItems(list(self.MODOS_REND))
        combo_modo.setCurrentText(modo)
        combo_modo.currentTextChanged.connect(self.recalcular)
        self.tabla.setCellWidget(idx, 6, combo_modo)

        self.tabla.setItem(idx, 7, QTableWidgetItem(tarifa))
        item_parcial = QTableWidgetItem("0.0000")
        item_parcial.setFlags(item_parcial.flags() & ~item_parcial.flags().ItemIsEditable)
        self.tabla.setItem(idx, 8, item_parcial)

    def _agregar_fila_vacia(self) -> None:
        self._bloqueando_senales = True
        self._insertar_fila("MAT", "NEW-01", "Nuevo recurso", "u", "1.0000", "1.0000", "DIRECTO", "0.0000")
        self._bloqueando_senales = False
        self.recalcular()

    def _eliminar_fila_actual(self) -> None:
        fila = self.tabla.currentRow()
        if fila >= 0:
            self.tabla.removeRow(fila)
            self.recalcular()

    def _al_editar_celda(self, fila: int, columna: int) -> None:
        if self._bloqueando_senales or columna == 8:
            return
        if columna in (3, 4):
            self._validar_numerica(fila, columna)
        self.recalcular()

    def _validar_numerica(self, fila: int, columna: int) -> None:
        """Pinta en rojo la cantidad o tarifa inválida, sin bloquear."""
        item = self.tabla.item(fila, columna)
        motivo = motivo_decimal(item.text() if item is not None else "")
        previo = self._bloqueando_senales
        self._bloqueando_senales = True
        marcar_celda_tabla(item, motivo is None, motivo or "")
        self._bloqueando_senales = previo

    @staticmethod
    def _texto_a_decimal(item: QTableWidgetItem | None, defecto: Decimal) -> Decimal:
        if item is None:
            return defecto
        try:
            return Decimal(item.text().strip().replace(",", "."))
        except InvalidOperation:
            return defecto

    def recalcular(self) -> ResultadoApu:
        """Ejecuta el motor ``calcular_apu`` sobre las filas actuales y actualiza totales."""
        componentes: list[LineaApuEntrada] = []
        for idx in range(self.tabla.rowCount()):
            combo_g = self.tabla.cellWidget(idx, 0)
            combo_m = self.tabla.cellWidget(idx, 6)
            grupo = (
                (combo_g.currentData() or "MAT") if isinstance(combo_g, QComboBox) else "MAT"
            )
            modo = combo_m.currentText() if isinstance(combo_m, QComboBox) else "DIRECTO"

            codigo = self.tabla.item(idx, 1).text() if self.tabla.item(idx, 1) else f"R-{idx+1}"
            desc = self.tabla.item(idx, 2).text() if self.tabla.item(idx, 2) else ""
            unidad = self.tabla.item(idx, 3).text() if self.tabla.item(idx, 3) else "u"
            cantidad = self._texto_a_decimal(self.tabla.item(idx, 4), Decimal("0"))
            rendimiento = self._texto_a_decimal(self.tabla.item(idx, 5), Decimal("1"))
            tarifa = self._texto_a_decimal(self.tabla.item(idx, 7), Decimal("0"))

            if modo == "HORARIO" and rendimiento <= Decimal("0"):
                rendimiento = Decimal("1")

            componentes.append(
                LineaApuEntrada(
                    codigo_recurso=codigo,
                    descripcion=desc,
                    unidad=unidad,
                    grupo=grupo,  # type: ignore[arg-type]
                    cantidad=max(Decimal("0"), cantidad),
                    tarifa=max(Decimal("0"), tarifa),
                    rendimiento=max(Decimal("0"), rendimiento),
                    tipo_rendimiento=modo,  # type: ignore[arg-type]
                )
            )

        resultado = calcular_apu(
            codigo=self.entrada_codigo.text().strip() or "SIN-COD",
            descripcion=self.entrada_descripcion.text().strip(),
            unidad=self.entrada_unidad.text().strip() or "u",
            componentes=componentes,
            porcentaje_indirectos=Decimal(f"{self.spin_indirectos.value():.4f}"),
        )
        self._ultimo_resultado = resultado

        self._bloqueando_senales = True
        for idx, linea in enumerate(resultado.lineas):
            item_p = self.tabla.item(idx, 8)
            if item_p is not None:
                item_p.setText(f"{linea.costo_parcial:.4f}")
        self._bloqueando_senales = False

        self.lbl_eq.setText(f"Equipos: {resultado.subtotal_equipo:.4f} USD")
        self.lbl_mo.setText(f"Mano de Obra: {resultado.subtotal_mano_obra:.4f} USD")
        self.lbl_mat.setText(f"Materiales: {resultado.subtotal_materiales:.4f} USD")
        self.lbl_tr.setText(f"Transporte: {resultado.subtotal_transporte:.4f} USD")
        self.lbl_cd.setText(f"Costo Directo: {resultado.costo_directo:.4f} USD")
        self.lbl_ci.setText(
            f"Indirectos ({resultado.porcentaje_indirectos:.2f}%): {resultado.costo_indirecto:.4f} USD"
        )
        self.lbl_pu.setText(f"PRECIO UNITARIO: {resultado.precio_unitario:.2f} USD")
        self.apu_recalculado.emit(resultado)
        return resultado

    @property
    def ultimo_resultado(self) -> ResultadoApu | None:
        return self._ultimo_resultado

    def cargar_datos(
        self,
        codigo: str,
        descripcion: str,
        unidad: str,
        lineas: list[LineaApuEntrada],
    ) -> ResultadoApu:
        """Reemplaza la cabecera y componentes del editor APU con datos cargados de BD/Excel."""
        self._bloqueando_senales = True
        self.entrada_codigo.setText(codigo)
        self.entrada_descripcion.setText(descripcion)
        self.entrada_unidad.setText(unidad)
        self.tabla.setRowCount(0)
        for lin in lineas:
            self._insertar_fila(
                lin.grupo,
                lin.codigo_recurso,
                lin.descripcion,
                lin.unidad,
                f"{lin.cantidad:.4f}",
                f"{lin.rendimiento:.4f}",
                lin.tipo_rendimiento,
                f"{lin.tarifa:.4f}",
            )
        self._bloqueando_senales = False
        resultado = self.recalcular()
        self._datos_de_ejemplo = False
        return resultado

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
