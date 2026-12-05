"""Módulo PySide6 para Calendario Laboral, Diagrama de Gantt, Cronograma Valorado y Curva S."""

from __future__ import annotations

from datetime import date
from decimal import Decimal, InvalidOperation

import matplotlib.dates as mdates
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import QDate, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QHeaderView,
    QLabel,
    QListWidget,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from src.nucleo.cronograma import (
    ActividadEntrada,
    CalendarioLaboral,
    EnlaceEntrada,
    ResultadoCronograma,
    calcular_cronograma_valorado,
)
from src.ui.cargador_ui import cargar_ui_en_widget


class ModuloCronogramaWidget(QWidget):
    """Módulo interactivo de Calendario/Feriados, Gantt visual, Valorado y Curva S."""

    cerrado = Signal()
    TIPOS_ENLACE = ("FS", "SS", "FF", "SF")

    def __init__(self, padre: QWidget | None = None) -> None:
        super().__init__(padre)
        self._ultimo_resultado: ResultadoCronograma | None = None
        self._feriados: set[date] = set()

        self._ui = cargar_ui_en_widget("modulo_cronograma.ui", self)

        self.fecha_inicio: QDateEdit = self._ui.findChild(QDateEdit, "fecha_inicio_cronograma")
        self.chk_sabado: QCheckBox = self._ui.findChild(QCheckBox, "chk_sabado_laborable")
        self.btn_agregar_act: QPushButton = self._ui.findChild(
            QPushButton, "btn_agregar_actividad_cron"
        )
        self.btn_eliminar_act: QPushButton = self._ui.findChild(
            QPushButton, "btn_eliminar_actividad_cron"
        )
        self.btn_calcular: QPushButton = self._ui.findChild(
            QPushButton, "btn_calcular_cronograma"
        )
        self.lbl_resumen: QLabel = self._ui.findChild(QLabel, "lbl_resumen_cronograma")

        self.tabla_actividades: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_actividades_cronograma"
        )
        self.fecha_feriado: QDateEdit = self._ui.findChild(QDateEdit, "fecha_nuevo_feriado")
        self.btn_agregar_feriado: QPushButton = self._ui.findChild(
            QPushButton, "btn_agregar_feriado"
        )
        self.lista_feriados: QListWidget = self._ui.findChild(QListWidget, "lista_feriados")
        self.btn_quitar_feriado: QPushButton = self._ui.findChild(
            QPushButton, "btn_quitar_feriado"
        )

        self.contenedor_gantt: QWidget = self._ui.findChild(QWidget, "contenedor_grafico_gantt")
        self.tabla_periodos: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_periodos_valorado"
        )
        self.contenedor_curva: QWidget = self._ui.findChild(
            QWidget, "contenedor_grafico_curva_s"
        )

        self.fecha_inicio.setDate(QDate(2026, 5, 4))
        self.fecha_feriado.setDate(QDate(2026, 5, 24))
        self._configurar_tablas()
        self._configurar_graficos()
        self._cargar_actividades_demo()
        self._conectar_senales()
        self.recalcular()
        self._datos_de_ejemplo = True

    def _configurar_tablas(self) -> None:
        self.tabla_actividades.setColumnCount(9)
        self.tabla_actividades.setHorizontalHeaderLabels(
            [
                "Código",
                "Actividad",
                "Duración (d)",
                "Predecesora",
                "Enlace",
                "Pospos. (d)",
                "Costo (USD)",
                "Inicio",
                "Fin",
            ]
        )
        self.tabla_actividades.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )

        self.tabla_periodos.setColumnCount(5)
        self.tabla_periodos.setHorizontalHeaderLabels(
            ["Período", "Parcial (USD)", "% Parcial", "Acumulado (USD)", "% Acumulado"]
        )
        self.tabla_periodos.horizontalHeader().setSectionResizeMode(
            QHeaderView.ResizeMode.Stretch
        )
        self.tabla_periodos.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)

    def _configurar_graficos(self) -> None:
        layout_g = QVBoxLayout(self.contenedor_gantt)
        layout_g.setContentsMargins(4, 4, 4, 4)
        self._fig_gantt = Figure(figsize=(8, 4), dpi=96)
        self._canvas_gantt = FigureCanvasQTAgg(self._fig_gantt)
        layout_g.addWidget(self._canvas_gantt)

        layout_c = QVBoxLayout(self.contenedor_curva)
        layout_c.setContentsMargins(4, 4, 4, 4)
        self._figura = Figure(figsize=(5, 3), dpi=96)
        self._canvas = FigureCanvasQTAgg(self._figura)
        layout_c.addWidget(self._canvas)

    def _marcar_editado(self, *_args) -> None:
        """Marca que la tabla ya no contiene solo los datos de ejemplo."""
        self._datos_de_ejemplo = False

    @property
    def datos_de_ejemplo(self) -> bool:
        """Indica si la tabla solo muestra los datos de ejemplo iniciales."""
        return self._datos_de_ejemplo

    def aceptar_como_real(self) -> None:
        """Marca el contenido actual como dato real para que pueda guardarse."""
        self._datos_de_ejemplo = False

    def _conectar_senales(self) -> None:
        self.btn_calcular.clicked.connect(self.recalcular)
        self.tabla_actividades.itemChanged.connect(self._marcar_editado)
        self.chk_sabado.stateChanged.connect(self.recalcular)
        self.btn_agregar_act.clicked.connect(self.agregar_actividad_vacia)
        self.btn_eliminar_act.clicked.connect(self.eliminar_actividad_actual)
        self.btn_agregar_feriado.clicked.connect(self.agregar_feriado_actual)
        self.btn_quitar_feriado.clicked.connect(self.quitar_feriado_actual)

    def _insertar_fila_actividad(
        self,
        cod: str,
        desc: str,
        dur: str,
        pred: str,
        tipo_enlace: str,
        posp: str,
        costo: str,
    ) -> None:
        i = self.tabla_actividades.rowCount()
        self.tabla_actividades.insertRow(i)
        self.tabla_actividades.setItem(i, 0, QTableWidgetItem(cod))
        self.tabla_actividades.setItem(i, 1, QTableWidgetItem(desc))
        self.tabla_actividades.setItem(i, 2, QTableWidgetItem(dur))
        self.tabla_actividades.setItem(i, 3, QTableWidgetItem(pred))

        combo = QComboBox(self.tabla_actividades)
        combo.addItems(list(self.TIPOS_ENLACE))
        combo.setCurrentText(tipo_enlace)
        self.tabla_actividades.setCellWidget(i, 4, combo)

        self.tabla_actividades.setItem(i, 5, QTableWidgetItem(posp))
        self.tabla_actividades.setItem(i, 6, QTableWidgetItem(costo))
        self.tabla_actividades.setItem(i, 7, QTableWidgetItem(""))
        self.tabla_actividades.setItem(i, 8, QTableWidgetItem(""))

    def _cargar_actividades_demo(self) -> None:
        datos = [
            ("A1", "Replanteo y preliminares", "10", "", "FS", "0", "4500.00"),
            ("A2", "Excavación y cimentación", "20", "A1", "FS", "0", "18500.00"),
            ("A3", "Estructura de hormigón", "30", "A2", "FS", "0", "42000.00"),
            ("A4", "Acabados e instalaciones", "20", "A3", "FS", "0", "25000.00"),
        ]
        for fila in datos:
            self._insertar_fila_actividad(*fila)

    def agregar_actividad_vacia(self) -> None:
        num = self.tabla_actividades.rowCount() + 1
        pred = self.tabla_actividades.item(num - 2, 0).text() if num > 1 and self.tabla_actividades.item(num - 2, 0) else ""
        self._insertar_fila_actividad(f"A{num}", f"Actividad {num}", "10", pred, "FS", "0", "5000.00")
        self.recalcular()

    def eliminar_actividad_actual(self) -> None:
        fila = self.tabla_actividades.currentRow()
        if fila >= 0:
            self.tabla_actividades.removeRow(fila)
            self.recalcular()

    def agregar_feriado(self, fecha: date) -> None:
        """Agrega un feriado al calendario laboral y recalcula el cronograma."""
        if fecha not in self._feriados:
            self._feriados.add(fecha)
            self._refrescar_lista_feriados()
            self.recalcular()

    def agregar_feriado_actual(self) -> None:
        qf = self.fecha_feriado.date()
        self.agregar_feriado(date(qf.year(), qf.month(), qf.day()))

    def quitar_feriado_actual(self) -> None:
        item = self.lista_feriados.currentItem()
        if item is None:
            return
        try:
            self._feriados.discard(date.fromisoformat(item.text()))
        except ValueError:
            return
        self._refrescar_lista_feriados()
        self.recalcular()

    def _refrescar_lista_feriados(self) -> None:
        self.lista_feriados.clear()
        for f in sorted(self._feriados):
            self.lista_feriados.addItem(f.isoformat())

    def construir_calendario(self) -> CalendarioLaboral:
        """Construye el CalendarioLaboral vigente según sábado laborable y feriados."""
        no_lab = frozenset({6}) if self.chk_sabado.isChecked() else frozenset({5, 6})
        return CalendarioLaboral(
            dias_no_laborables_semana=no_lab,
            feriados=frozenset(self._feriados),
        )

    def actividades_entrada(self) -> tuple[list[ActividadEntrada], list[EnlaceEntrada]]:
        """Extrae de la tabla las actividades y los enlaces con sus valores actuales."""
        actividades: list[ActividadEntrada] = []
        enlaces: list[EnlaceEntrada] = []
        for i in range(self.tabla_actividades.rowCount()):
            cod = (
                self.tabla_actividades.item(i, 0).text().strip()
                if self.tabla_actividades.item(i, 0)
                else f"A{i+1}"
            )
            desc = (
                self.tabla_actividades.item(i, 1).text().strip()
                if self.tabla_actividades.item(i, 1)
                else ""
            )
            try:
                dur = max(1, int(self.tabla_actividades.item(i, 2).text().strip()))
            except (AttributeError, ValueError):
                dur = 1
            pred = (
                self.tabla_actividades.item(i, 3).text().strip()
                if self.tabla_actividades.item(i, 3)
                else ""
            )
            combo_enl = self.tabla_actividades.cellWidget(i, 4)
            tipo_enl = combo_enl.currentText() if isinstance(combo_enl, QComboBox) else "FS"
            try:
                posp = int(self.tabla_actividades.item(i, 5).text().strip())
            except (AttributeError, ValueError):
                posp = 0
            try:
                costo = Decimal(
                    self.tabla_actividades.item(i, 6).text().strip().replace(",", ".")
                )
            except (AttributeError, InvalidOperation):
                costo = Decimal("0")

            actividades.append(ActividadEntrada(cod, desc, dur, max(Decimal("0"), costo)))
            if pred:
                enlaces.append(EnlaceEntrada(pred, cod, tipo=tipo_enl, posposicion_dias=posp))  # type: ignore[arg-type]
        return actividades, enlaces

    def cargar_desde_bd(
        self,
        fecha_inicio: date,
        actividades: list[ActividadEntrada],
        enlaces: list[EnlaceEntrada],
    ) -> None:
        """Repuebla la tabla con las actividades y enlaces guardados del proyecto."""
        predecesoras = {enlace.codigo_sucesora: enlace for enlace in enlaces}
        self.tabla_actividades.setRowCount(0)
        for actividad in actividades:
            enlace = predecesoras.get(actividad.codigo)
            self._insertar_fila_actividad(
                actividad.codigo,
                actividad.descripcion,
                str(actividad.duracion_dias),
                enlace.codigo_predecesora if enlace else "",
                enlace.tipo if enlace else "FS",
                str(enlace.posposicion_dias) if enlace else "0",
                f"{actividad.costo_total:.2f}",
            )
        self.fecha_inicio.setDate(
            QDate(fecha_inicio.year, fecha_inicio.month, fecha_inicio.day)
        )
        self.recalcular()

    def recalcular(self) -> ResultadoCronograma:
        """Ejecuta el motor ``calcular_cronograma_valorado`` y actualiza Gantt y Curva S."""
        qfecha = self.fecha_inicio.date()
        inicio_py = date(qfecha.year(), qfecha.month(), qfecha.day())
        calendario = self.construir_calendario()

        actividades, enlaces = self.actividades_entrada()

        try:
            resultado = calcular_cronograma_valorado(inicio_py, actividades, enlaces, calendario)
        except ValueError as exc:
            QMessageBox.warning(self, "Error en Cronograma", str(exc))
            return self._ultimo_resultado or calcular_cronograma_valorado(inicio_py, [], [], calendario)

        self._ultimo_resultado = resultado

        for i, act_p in enumerate(resultado.actividades):
            self.tabla_actividades.setItem(i, 7, QTableWidgetItem(act_p.fecha_inicio.isoformat()))
            self.tabla_actividades.setItem(i, 8, QTableWidgetItem(act_p.fecha_fin.isoformat()))

        self.tabla_periodos.setRowCount(len(resultado.periodos))
        for i, per in enumerate(resultado.periodos):
            self.tabla_periodos.setItem(i, 0, QTableWidgetItem(per.etiqueta))
            self.tabla_periodos.setItem(i, 1, QTableWidgetItem(f"{per.monto_parcial:.2f}"))
            self.tabla_periodos.setItem(i, 2, QTableWidgetItem(f"{per.porcentaje_parcial:.2f}%"))
            self.tabla_periodos.setItem(i, 3, QTableWidgetItem(f"{per.monto_acumulado:.2f}"))
            self.tabla_periodos.setItem(i, 4, QTableWidgetItem(f"{per.porcentaje_acumulado:.2f}%"))

        ruta = " → ".join(resultado.ruta_critica)
        texto_ruta = f" | Ruta crítica: {ruta}" if ruta else ""
        self.lbl_resumen.setText(
            f"Duración: {resultado.duracion_total_laborable} días hábiles | "
            f"Fin: {resultado.fecha_fin_proyecto.isoformat()} | "
            f"Total: {resultado.monto_total_programado:.2f} USD"
            f"{texto_ruta}"
        )
        self._dibujar_gantt(resultado)
        self._dibujar_curva_s(resultado)
        return resultado

    def _dibujar_gantt(self, resultado: ResultadoCronograma) -> None:
        # Invariante Qt/Matplotlib: fig.clear() + draw_idle(), nunca plt.close()
        self._fig_gantt.clear()
        eje = self._fig_gantt.add_subplot(111)
        if resultado.actividades:
            acts = list(reversed(resultado.actividades))
            etiquetas = [f"{a.codigo}: {a.descripcion[:28]}" for a in acts]
            inicios = [mdates.date2num(a.fecha_inicio) for a in acts]
            anchos = [max(1, (a.fecha_fin - a.fecha_inicio).days + 1) for a in acts]

            barras = eje.barh(etiquetas, anchos, left=inicios, height=0.55, color="#2E75B6", alpha=0.85)
            for barra, act in zip(barras, acts):
                eje.text(
                    barra.get_x() + barra.get_width() + 0.4,
                    barra.get_y() + barra.get_height() / 2,
                    f"{act.duracion_dias}d (${act.costo_total:,.0f})",
                    va="center",
                    fontsize=8,
                    color="#1F4E78",
                )
            eje.xaxis_date()
            eje.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
            eje.tick_params(axis="x", rotation=25, labelsize=8)
            eje.grid(True, axis="x", linestyle="--", alpha=0.4)
        eje.set_title("Diagrama de Gantt del Proyecto", fontsize=10)
        self._fig_gantt.tight_layout()
        self._canvas_gantt.draw_idle()

    def _dibujar_curva_s(self, resultado: ResultadoCronograma) -> None:
        self._figura.clear()
        eje = self._figura.add_subplot(111)
        if resultado.periodos:
            etiquetas = [p.etiqueta for p in resultado.periodos]
            parciales = [float(p.monto_parcial) for p in resultado.periodos]
            acum_pct = [float(p.porcentaje_acumulado) for p in resultado.periodos]

            eje.bar(etiquetas, parciales, alpha=0.45, color="#4e79a7", label="Parcial (USD)")
            eje.set_ylabel("Monto Parcial (USD)", color="#4e79a7")
            eje.tick_params(axis="x", rotation=30, labelsize=8)

            eje2 = eje.twinx()
            eje2.plot(etiquetas, acum_pct, marker="o", linewidth=2.0, color="#e15759", label="Curva S (%)")
            eje2.set_ylabel("Avance Acumulado (%)", color="#e15759")
            eje2.set_ylim(0, 108)
            eje.grid(True, linestyle="--", alpha=0.35)
        eje.set_title("Cronograma Valorado y Curva S", fontsize=9)
        self._figura.tight_layout()
        self._canvas.draw_idle()

    @property
    def ultimo_resultado(self) -> ResultadoCronograma | None:
        return self._ultimo_resultado

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
