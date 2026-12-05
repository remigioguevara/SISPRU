"""Módulo PySide6 para consulta, gráfico histórico e importación de Índices INEC (.pro)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QThread, Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFileDialog,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)
from sqlalchemy import Engine, select

from src.datos.conexion import abrir_sesion, respaldar_base_datos
from src.datos.importador_excel import ResultadoImportacionIpco, importar_indices_ipco_inec
from src.datos.migrador_legacy import ResultadoMigracion, migrar_indices_pro
from src.datos.modelos import IndicePrecio, ValorIndicePrecio
from src.datos.repositorios import guardar_valor_indice_mensual
from src.ui.cargador_ui import cargar_ui_en_widget


class HiloMigracionIndices(QThread):
    """Ejecuta la importación de Indices.pro en segundo plano sin congelar la UI."""

    completado = Signal(object)
    error = Signal(str)

    def __init__(self, ruta_pro: Path, motor: Engine, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._ruta_pro = ruta_pro
        self._motor = motor

    def run(self) -> None:
        try:
            resultado = migrar_indices_pro(self._ruta_pro, self._motor)
            self.completado.emit(resultado)
        except Exception as exc:
            self.error.emit(str(exc))


class HiloImportacionIpco(QThread):
    """Ejecuta la importación de planillas IPCO/IPC INEC (.xlsx/.csv) en segundo plano."""

    completado = Signal(object)
    error = Signal(str)

    def __init__(self, ruta_archivo: Path, motor: Engine, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._ruta_archivo = ruta_archivo
        self._motor = motor

    def run(self) -> None:
        try:
            resultado = importar_indices_ipco_inec(self._ruta_archivo, self._motor)
            self.completado.emit(resultado)
        except Exception as exc:
            self.error.emit(str(exc))


class ModuloIndicesWidget(QWidget):
    """Widget modular para explorar el catálogo INEC e importar archivos Indices.pro."""

    cerrado = Signal()

    def __init__(self, motor: Engine, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._motor = motor
        self._hilo_migracion: HiloMigracionIndices | None = None
        self._indices_en_memoria: list[tuple[int, str, str, str]] = []

        self._ui = cargar_ui_en_widget("modulo_indices.ui", self)

        self.entrada_buscar: QLineEdit = self._ui.findChild(QLineEdit, "entrada_buscar_indice")
        self.btn_importar_ipco: QPushButton = self._ui.findChild(
            QPushButton, "btn_importar_ipco_inec"
        )
        self.btn_importar: QPushButton = self._ui.findChild(QPushButton, "btn_importar_pro")
        self.btn_actualizar: QPushButton = self._ui.findChild(QPushButton, "btn_actualizar_indices")
        self.barra_progreso: QProgressBar = self._ui.findChild(QProgressBar, "barra_progreso_indices")
        self.tabla_catalogo: QTableWidget = self._ui.findChild(QTableWidget, "tabla_catalogo_indices")
        self.tabla_serie: QTableWidget = self._ui.findChild(QTableWidget, "tabla_serie_indice")
        self.contenedor_grafico: QWidget = self._ui.findChild(QWidget, "contenedor_grafico_indice")
        self.spin_anio: QSpinBox = self._ui.findChild(QSpinBox, "spin_anio_indice")
        self.spin_mes: QSpinBox = self._ui.findChild(QSpinBox, "spin_mes_indice")
        self.spin_valor: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_valor_indice")
        self.btn_guardar_valor: QPushButton = self._ui.findChild(
            QPushButton, "btn_guardar_valor_indice"
        )
        self.etiqueta_estado: QLabel = self._ui.findChild(QLabel, "etiqueta_estado_indices")
        self._indice_seleccionado_id: int | None = None
        self._indice_seleccionado_desc: str = ""

        self._configurar_tablas()
        self._configurar_grafico()
        self._conectar_senales()
        self.cargar_catalogo()

    def _configurar_tablas(self) -> None:
        self.tabla_catalogo.setColumnCount(3)
        self.tabla_catalogo.setHorizontalHeaderLabels(["Código", "Descripción", "Categoría"])
        self.tabla_catalogo.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )
        self.tabla_catalogo.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

        self.tabla_serie.setColumnCount(3)
        self.tabla_serie.setHorizontalHeaderLabels(["Año", "Mes", "Valor Índice"])
        self.tabla_serie.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_serie.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

    def _configurar_grafico(self) -> None:
        layout = QVBoxLayout(self.contenedor_grafico)
        layout.setContentsMargins(4, 4, 4, 4)
        self._figura = Figure(figsize=(5, 3), dpi=96)
        self._canvas = FigureCanvasQTAgg(self._figura)
        layout.addWidget(self._canvas)

    def _conectar_senales(self) -> None:
        self.entrada_buscar.textChanged.connect(self._filtrar_tabla_catalogo)
        self.btn_actualizar.clicked.connect(self.cargar_catalogo)
        self.btn_importar_ipco.clicked.connect(self.seleccionar_e_importar_ipco)
        self.btn_importar.clicked.connect(self.seleccionar_e_importar_pro)
        self.tabla_catalogo.itemSelectionChanged.connect(self._al_seleccionar_indice)
        self.btn_guardar_valor.clicked.connect(self.guardar_valor_mensual_actual)

    def cargar_catalogo(self) -> None:
        """Consulta el catálogo de índices desde SQLite y refresca la grilla."""
        with abrir_sesion(self._motor) as sesion:
            filas = sesion.scalars(
                select(IndicePrecio).order_by(IndicePrecio.orden, IndicePrecio.codigo)
            ).all()
            self._indices_en_memoria = [
                (f.id, f.codigo, f.descripcion, f.categoria or "") for f in filas
            ]
        self._poblar_tabla_catalogo(self._indices_en_memoria)
        self.etiqueta_estado.setText(
            f"Catálogo cargado: {len(self._indices_en_memoria)} índices INEC."
        )

    def _poblar_tabla_catalogo(self, registros: list[tuple[int, str, str, str]]) -> None:
        self.tabla_catalogo.setRowCount(len(registros))
        for fila_idx, (ind_id, codigo, desc, cat) in enumerate(registros):
            item_cod = QTableWidgetItem(codigo)
            item_cod.setData(256, ind_id)
            self.tabla_catalogo.setItem(fila_idx, 0, item_cod)
            self.tabla_catalogo.setItem(fila_idx, 1, QTableWidgetItem(desc))
            self.tabla_catalogo.setItem(fila_idx, 2, QTableWidgetItem(cat))

    def _filtrar_tabla_catalogo(self, texto: str) -> None:
        filtro = texto.strip().lower()
        if not filtro:
            self._poblar_tabla_catalogo(self._indices_en_memoria)
            return
        filtrados = [
            reg
            for reg in self._indices_en_memoria
            if filtro in reg[1].lower() or filtro in reg[2].lower() or filtro in reg[3].lower()
        ]
        self._poblar_tabla_catalogo(filtrados)

    def _al_seleccionar_indice(self) -> None:
        filas = self.tabla_catalogo.selectionModel().selectedRows()
        if not filas:
            return
        fila = filas[0].row()
        item_cod = self.tabla_catalogo.item(fila, 0)
        item_desc = self.tabla_catalogo.item(fila, 1)
        if item_cod is None:
            return
        indice_id = int(item_cod.data(256))
        descripcion = item_desc.text() if item_desc else ""
        self._indice_seleccionado_id = indice_id
        self._indice_seleccionado_desc = descripcion
        self._cargar_serie_indice(indice_id, descripcion)

    def guardar_valor_mensual_actual(self) -> bool:
        """Guarda o actualiza el valor mensual (año, mes) del índice INEC seleccionado."""
        if self._indice_seleccionado_id is None:
            QMessageBox.information(
                self, "Sin selección", "Seleccione primero un índice del catálogo izquierdo."
            )
            return False
        anio = self.spin_anio.value()
        mes = self.spin_mes.value()
        valor = Decimal(f"{self.spin_valor.value():.4f}")
        guardar_valor_indice_mensual(self._motor, self._indice_seleccionado_id, anio, mes, valor)
        self._cargar_serie_indice(self._indice_seleccionado_id, self._indice_seleccionado_desc)
        self.etiqueta_estado.setText(
            f"Valor guardado para '{self._indice_seleccionado_desc}': {anio}-{mes:02d} = {valor:.4f}"
        )
        return True

    def _cargar_serie_indice(self, indice_id: int, descripcion: str) -> None:
        with abrir_sesion(self._motor) as sesion:
            valores = sesion.scalars(
                select(ValorIndicePrecio)
                .where(ValorIndicePrecio.indice_id == indice_id)
                .order_by(ValorIndicePrecio.anio, ValorIndicePrecio.mes)
            ).all()
            datos = [(v.anio, v.mes, v.valor) for v in valores]

        self.tabla_serie.setRowCount(len(datos))
        for i, (anio, mes, val) in enumerate(datos):
            self.tabla_serie.setItem(i, 0, QTableWidgetItem(str(anio)))
            self.tabla_serie.setItem(i, 1, QTableWidgetItem(f"{mes:02d}"))
            self.tabla_serie.setItem(i, 2, QTableWidgetItem(f"{val:.4f}"))

        # Invariante Qt/Matplotlib: nunca usar plt.close(), solo fig.clear() + draw_idle()
        self._figura.clear()
        eje = self._figura.add_subplot(111)
        serie_positiva = [(a + (m - 1) / 12.0, float(v)) for a, m, v in datos if v > 0]
        if serie_positiva:
            xs, ys = zip(*serie_positiva)
            eje.plot(xs, ys, linewidth=1.6, color="#1f77b4")
            eje.set_ylabel("Índice")
            eje.set_xlabel("Año")
            eje.grid(True, linestyle="--", alpha=0.4)
        eje.set_title(descripcion[:60], fontsize=9)
        self._figura.tight_layout()
        self._canvas.draw_idle()

    def seleccionar_e_importar_ipco(self) -> None:
        """Abre diálogo de selección e importa una planilla IPCO/IPC INEC (.xlsx/.csv)."""
        ruta_str, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar Planilla IPCO / IPC del INEC (.xlsx o .csv)",
            "",
            "Planillas INEC (*.xlsx *.xlsm *.csv);;Todos los archivos (*.*)",
        )
        if not ruta_str:
            return
        self.importar_archivo_ipco(Path(ruta_str))

    def _respaldar_antes_de_importar(self) -> None:
        """Copia la base antes de migrar o importar índices."""
        try:
            ruta = self._motor.url.database
        except Exception:  # pragma: no cover - motor sin archivo asociado
            return
        if not ruta or str(ruta) == ":memory:":
            return
        respaldar_base_datos(ruta)

    def importar_archivo_ipco(self, ruta_archivo: Path) -> None:
        """Inicia la importación en segundo plano de una planilla IPCO/IPC INEC."""
        self._respaldar_antes_de_importar()
        self.btn_importar_ipco.setEnabled(False)
        self.btn_importar.setEnabled(False)
        self.barra_progreso.setVisible(True)
        self.barra_progreso.setRange(0, 0)
        self.etiqueta_estado.setText(f"Importando IPCO INEC ({ruta_archivo.name})...")

        self._hilo_ipco = HiloImportacionIpco(ruta_archivo, self._motor, self)
        self._hilo_ipco.completado.connect(self._al_completar_ipco)
        self._hilo_ipco.error.connect(self._al_fallar_migracion)
        self._hilo_ipco.start()

    def _al_completar_ipco(self, resultado: ResultadoImportacionIpco) -> None:
        self.barra_progreso.setRange(0, 100)
        self.barra_progreso.setValue(100)
        self.barra_progreso.setVisible(False)
        self.btn_importar_ipco.setEnabled(True)
        self.btn_importar.setEnabled(True)
        self.cargar_catalogo()
        self.etiqueta_estado.setText(
            f"IPCO INEC importado: {resultado.indices_procesados} índices, "
            f"{resultado.valores_mensuales_guardados} valores mensuales actualizados."
        )

    def seleccionar_e_importar_pro(self) -> None:
        """Abre diálogo de selección y lanza la importación de histórico .pro en QThread."""
        ruta_str, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo histórico de índices (.pro)",
            "",
            "Histórico de Índices (*.pro);;Todos los archivos (*.*)",
        )
        if not ruta_str:
            return
        self.importar_archivo_pro(Path(ruta_str))

    def importar_archivo_pro(self, ruta_pro: Path) -> None:
        """Inicia la importación en segundo plano de un archivo Indices.pro."""
        self._respaldar_antes_de_importar()
        self.btn_importar.setEnabled(False)
        self.barra_progreso.setVisible(True)
        self.barra_progreso.setRange(0, 0)
        self.etiqueta_estado.setText(f"Importando {ruta_pro.name} en segundo plano...")

        self._hilo_migracion = HiloMigracionIndices(ruta_pro, self._motor, self)
        self._hilo_migracion.completado.connect(self._al_completar_migracion)
        self._hilo_migracion.error.connect(self._al_fallar_migracion)
        self._hilo_migracion.start()

    def _al_completar_migracion(self, resultado: ResultadoMigracion) -> None:
        self.barra_progreso.setRange(0, 100)
        self.barra_progreso.setValue(100)
        self.barra_progreso.setVisible(False)
        self.btn_importar.setEnabled(True)
        self.cargar_catalogo()
        self.etiqueta_estado.setText(
            f"Importación finalizada: {resultado.indices_importados} índices nuevos, "
            f"{resultado.valores_importados} valores históricos."
        )

    def _al_fallar_migracion(self, mensaje: str) -> None:
        self.barra_progreso.setVisible(False)
        self.btn_importar_ipco.setEnabled(True)
        self.btn_importar.setEnabled(True)
        self.etiqueta_estado.setText(f"Error en importación: {mensaje}")
        QMessageBox.critical(self, "Error de Importación", mensaje)

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
