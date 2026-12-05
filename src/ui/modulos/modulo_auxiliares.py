"""Módulo PySide6 para Cuadros Auxiliares de Equipo, Mano de Obra y Transporte."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)
from sqlalchemy import Engine

from src.datos.repositorios import (
    guardar_auxiliar_equipo_en_bd,
    guardar_auxiliar_mo_en_bd,
    guardar_recurso,
)
from src.nucleo.apu import (
    PartidaAuxiliar,
    ResultadoAuxiliarManoObra,
    ResultadoAuxiliarTransporte,
    calcular_auxiliar_equipo,
    calcular_auxiliar_mano_obra,
    calcular_auxiliar_transporte,
)
from src.ui.cargador_ui import cargar_ui_en_widget


class ModuloAuxiliaresWidget(QWidget):
    """Cuadros Auxiliares interactivos conectados al Catálogo de Recursos de la Base Activa."""

    cerrado = Signal()
    recurso_actualizado = Signal(str)

    def __init__(
        self,
        motor: Engine,
        obtener_base_id: Callable[[], int],
        padre: QWidget | None = None,
    ) -> None:
        super().__init__(padre)
        self._motor = motor
        self._obtener_base_id = obtener_base_id
        self._ultimo_eq: Decimal = Decimal("0")
        self._ultimo_mo: ResultadoAuxiliarManoObra | None = None
        self._ultimo_tr: ResultadoAuxiliarTransporte | None = None

        self._ui = cargar_ui_en_widget("modulo_auxiliares.ui", self)

        # 1. Equipo
        self.entrada_cod_eq: QLineEdit = self._ui.findChild(QLineEdit, "entrada_codigo_eq")
        self.entrada_desc_eq: QLineEdit = self._ui.findChild(QLineEdit, "entrada_desc_eq")
        self.tabla_eq: QTableWidget = self._ui.findChild(QTableWidget, "tabla_aux_equipo")
        self.lbl_total_eq: QLabel = self._ui.findChild(QLabel, "lbl_total_aux_eq")
        self.btn_guardar_eq: QPushButton = self._ui.findChild(QPushButton, "btn_guardar_aux_eq")

        # 2. Mano de Obra
        self.entrada_cod_mo: QLineEdit = self._ui.findChild(QLineEdit, "entrada_codigo_mo")
        self.entrada_desc_mo: QLineEdit = self._ui.findChild(QLineEdit, "entrada_desc_mo")
        self.spin_sal_ley: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_salario_ley")
        self.spin_transp_mo: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_transporte_mo"
        )
        self.spin_horas_mo: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_horas_mo")
        self.tabla_mo: QTableWidget = self._ui.findChild(QTableWidget, "tabla_aux_mo")
        self.lbl_total_mo: QLabel = self._ui.findChild(QLabel, "lbl_total_aux_mo")
        self.btn_guardar_mo: QPushButton = self._ui.findChild(QPushButton, "btn_guardar_aux_mo")

        # 3. Transporte
        self.entrada_cod_tr: QLineEdit = self._ui.findChild(QLineEdit, "entrada_codigo_tr")
        self.entrada_desc_tr: QLineEdit = self._ui.findChild(QLineEdit, "entrada_desc_tr")
        self.spin_tarifa_tr: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_tarifa_tr")
        self.spin_cap_tr: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_capacidad_tr")
        self.spin_tu_tr: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_tiempo_util_tr"
        )
        self.spin_vel_tr: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_velocidad_tr")
        self.spin_dist_tr: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_distancia_tr"
        )
        self.spin_tf_tr: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_tiempo_fijo_tr"
        )
        self.spin_fc_tr: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_compactacion_tr"
        )
        self.lbl_res_tr: QLabel = self._ui.findChild(QLabel, "lbl_resultado_tr")
        self.btn_guardar_tr: QPushButton = self._ui.findChild(QPushButton, "btn_guardar_aux_tr")

        self._configurar_tablas()
        self._conectar_senales()
        self.recalcular_equipo()
        self.recalcular_mo()
        self.recalcular_transporte()

    def _configurar_tablas(self) -> None:
        self.tabla_eq.setColumnCount(2)
        self.tabla_eq.setHorizontalHeaderLabels(["Partida de Costo Horario", "Valor (USD/h)"])
        self.tabla_eq.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        partidas_eq = [
            ("Depreciación", "12.5000"),
            ("Interés y Seguros", "3.0000"),
            ("Mantenimiento y Reparaciones", "6.2500"),
            ("Combustibles y Lubricantes", "13.2500"),
            ("Neumáticos / Rodaje", "2.5000"),
        ]
        self.tabla_eq.setRowCount(len(partidas_eq))
        for i, (desc, val) in enumerate(partidas_eq):
            self.tabla_eq.setItem(i, 0, QTableWidgetItem(desc))
            self.tabla_eq.setItem(i, 1, QTableWidgetItem(val))

        self.tabla_mo.setColumnCount(2)
        self.tabla_mo.setHorizontalHeaderLabels(["Beneficio / Adicional de Ley", "Valor (USD/mes)"])
        self.tabla_mo.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        partidas_mo = [
            ("Aporte Patronal IESS (11.15%)", "51.2900"),
            ("Décimo Tercero", "38.3300"),
            ("Décimo Cuarto", "38.3300"),
            ("Fondos de Reserva", "38.3300"),
            ("Vacaciones y Ropa de Trabajo", "24.7200"),
        ]
        self.tabla_mo.setRowCount(len(partidas_mo))
        for i, (desc, val) in enumerate(partidas_mo):
            self.tabla_mo.setItem(i, 0, QTableWidgetItem(desc))
            self.tabla_mo.setItem(i, 1, QTableWidgetItem(val))

    def _conectar_senales(self) -> None:
        self.tabla_eq.cellChanged.connect(lambda _r, _c: self.recalcular_equipo())
        self.btn_guardar_eq.clicked.connect(self.guardar_equipo_en_catalogo)

        self.tabla_mo.cellChanged.connect(lambda _r, _c: self.recalcular_mo())
        self.spin_sal_ley.valueChanged.connect(self.recalcular_mo)
        self.spin_transp_mo.valueChanged.connect(self.recalcular_mo)
        self.spin_horas_mo.valueChanged.connect(self.recalcular_mo)
        self.btn_guardar_mo.clicked.connect(self.guardar_mo_en_catalogo)

        for spin in (
            self.spin_tarifa_tr,
            self.spin_cap_tr,
            self.spin_tu_tr,
            self.spin_vel_tr,
            self.spin_dist_tr,
            self.spin_tf_tr,
            self.spin_fc_tr,
        ):
            spin.valueChanged.connect(self.recalcular_transporte)
        self.btn_guardar_tr.clicked.connect(self.guardar_transporte_en_catalogo)

    @staticmethod
    def _leer_partidas(tabla: QTableWidget) -> list[PartidaAuxiliar]:
        partidas: list[PartidaAuxiliar] = []
        for i in range(tabla.rowCount()):
            desc = tabla.item(i, 0).text().strip() if tabla.item(i, 0) else f"Partida {i+1}"
            try:
                val = Decimal(tabla.item(i, 1).text().strip().replace(",", "."))
            except (AttributeError, InvalidOperation):
                val = Decimal("0")
            partidas.append(PartidaAuxiliar(desc, max(Decimal("0"), val)))
        return partidas

    def recalcular_equipo(self) -> Decimal:
        total = calcular_auxiliar_equipo(self._leer_partidas(self.tabla_eq))
        self._ultimo_eq = total
        self.lbl_total_eq.setText(f"Costo Horario Total Equipo: {total:.4f} USD/h")
        return total

    def recalcular_mo(self) -> ResultadoAuxiliarManoObra:
        res = calcular_auxiliar_mano_obra(
            salario_ley=Decimal(f"{self.spin_sal_ley.value():.4f}"),
            adicionales=self._leer_partidas(self.tabla_mo),
            transporte=Decimal(f"{self.spin_transp_mo.value():.4f}"),
            horas_laborables=Decimal(f"{self.spin_horas_mo.value():.4f}"),
        )
        self._ultimo_mo = res
        self.lbl_total_mo.setText(
            f"Costo Mensual: {res.costo_mensual_total:.2f} USD | "
            f"Salario Real Hora: {res.salario_real_hora:.4f} USD/h"
        )
        return res

    def recalcular_transporte(self) -> ResultadoAuxiliarTransporte:
        res = calcular_auxiliar_transporte(
            tarifa_horaria_equipo=Decimal(f"{self.spin_tarifa_tr.value():.4f}"),
            capacidad=Decimal(f"{self.spin_cap_tr.value():.4f}"),
            tiempo_util_min=Decimal(f"{self.spin_tu_tr.value():.4f}"),
            velocidad_km_h=Decimal(f"{self.spin_vel_tr.value():.4f}"),
            distancia_km=Decimal(f"{self.spin_dist_tr.value():.4f}"),
            tiempo_fijo_min=Decimal(f"{self.spin_tf_tr.value():.4f}"),
            factor_compactacion=Decimal(f"{self.spin_fc_tr.value():.4f}"),
        )
        self._ultimo_tr = res
        self.lbl_res_tr.setText(
            f"Ciclo: {res.tiempo_ciclo_min:.2f} min | Ciclos/h: {res.ciclos_por_hora:.2f} | "
            f"Rendimiento: {res.rendimiento_horario:.4f} m³/h | "
            f"Costo Unitario: {res.costo_unitario_transporte:.4f} USD/m³"
        )
        return res

    def guardar_equipo_en_catalogo(self) -> Decimal:
        cod = self.entrada_cod_eq.text().strip() or "EQ-AUX"
        desc = self.entrada_desc_eq.text().strip() or cod
        _rec_id, tarifa = guardar_auxiliar_equipo_en_bd(
            self._motor, self._obtener_base_id(), cod, desc, self._leer_partidas(self.tabla_eq)
        )
        self.recurso_actualizado.emit(cod)
        return tarifa

    def guardar_mo_en_catalogo(self) -> Decimal:
        cod = self.entrada_cod_mo.text().strip() or "MO-AUX"
        desc = self.entrada_desc_mo.text().strip() or cod
        _rec_id, salario_h = guardar_auxiliar_mo_en_bd(
            self._motor,
            self._obtener_base_id(),
            cod,
            desc,
            salario_ley=Decimal(f"{self.spin_sal_ley.value():.4f}"),
            adicionales=self._leer_partidas(self.tabla_mo),
            transporte=Decimal(f"{self.spin_transp_mo.value():.4f}"),
            horas_laborables=Decimal(f"{self.spin_horas_mo.value():.4f}"),
        )
        self.recurso_actualizado.emit(cod)
        return salario_h

    def guardar_transporte_en_catalogo(self) -> Decimal:
        res = self.recalcular_transporte()
        cod = self.entrada_cod_tr.text().strip() or "TR-AUX"
        desc = self.entrada_desc_tr.text().strip() or cod
        guardar_recurso(
            self._motor,
            self._obtener_base_id(),
            "TR",
            cod,
            desc,
            "m3",
            res.costo_unitario_transporte,
        )
        self.recurso_actualizado.emit(cod)
        return res.costo_unitario_transporte

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
