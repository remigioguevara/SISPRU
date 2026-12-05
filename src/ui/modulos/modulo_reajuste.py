"""Módulo PySide6 para Fórmula Polinómica, Cuadrilla Tipo y Planillas de Ejecución."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Callable

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QWidget,
)

from src.datos.repositorios import PlanillaCargada
from src.nucleo.presupuesto import RecursoConsolidado
from src.nucleo.reajuste import (
    CategoriaCuadrillaEntrada,
    DescuentoEntrada,
    ItemPlanillaEntrada,
    ResultadoCuadrillaTipo,
    ResultadoFormulaPolinomica,
    ResultadoMulta,
    ResultadoPlanillaNormativa,
    ResultadoReajuste,
    ResultadoVariacionesObra,
    TerminoFormulaEntrada,
    TerminoReajusteEntrada,
    calcular_coeficientes_polinomica,
    calcular_cuadrilla_tipo,
    calcular_multa_contractual,
    calcular_planilla_normativa,
    calcular_reajuste_precios,
    evaluar_variaciones_obra,
)
from src.ui.cargador_ui import cargar_ui_en_widget


class ModuloReajusteWidget(QWidget):
    """Módulo completo de Fórmula Polinómica, Cuadrilla Tipo y Liquidación de Planillas."""

    cerrado = Signal()
    planilla_cambiada = Signal(int)
    planilla_nueva = Signal()

    def __init__(
        self,
        obtener_desglose_presupuesto: Callable[[], list[RecursoConsolidado]] | None = None,
        padre: QWidget | None = None,
    ) -> None:
        super().__init__(padre)
        self._obtener_desglose = obtener_desglose_presupuesto
        self._ultima_formula: ResultadoFormulaPolinomica | None = None
        self._ultimo_reajuste: ResultadoReajuste | None = None
        self._ultima_cuadrilla: ResultadoCuadrillaTipo | None = None
        self._ultima_planilla: ResultadoPlanillaNormativa | None = None
        self._ultimas_variaciones: ResultadoVariacionesObra | None = None

        self._ui = cargar_ui_en_widget("modulo_reajuste.ui", self)

        # 1. Fórmula Polinómica
        self.spin_p0: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_valor_planilla_base"
        )
        self.btn_generar_pres: QPushButton = self._ui.findChild(
            QPushButton, "btn_generar_desde_presupuesto"
        )
        self.btn_calcular: QPushButton = self._ui.findChild(QPushButton, "btn_calcular_reajuste")
        self.tabla: QTableWidget = self._ui.findChild(QTableWidget, "tabla_formula_polinomica")
        self.lbl_suma: QLabel = self._ui.findChild(QLabel, "lbl_suma_coeficientes")
        self.lbl_fr: QLabel = self._ui.findChild(QLabel, "lbl_factor_reajuste")
        self.lbl_pr: QLabel = self._ui.findChild(QLabel, "lbl_valor_reajustado")
        self.lbl_r: QLabel = self._ui.findChild(QLabel, "lbl_monto_reajuste")

        # 2. Cuadrilla Tipo
        self.btn_calcular_cuad: QPushButton = self._ui.findChild(
            QPushButton, "btn_calcular_cuadrilla"
        )
        self.lbl_suma_cuad: QLabel = self._ui.findChild(QLabel, "lbl_suma_cuadrilla")
        self.tabla_cuadrilla: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_cuadrilla_tipo"
        )

        # 3. Planillas de Avance y Liquidación (P0 Neto LOSNCP)
        self.combo_estado_reajuste: QComboBox = self._ui.findChild(
            QComboBox, "combo_estado_reajuste_planilla"
        )
        self.spin_anticipo: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_anticipo_pct"
        )
        self.spin_multa: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_multa_planilla"
        )
        self.btn_calcular_planilla: QPushButton = self._ui.findChild(
            QPushButton, "btn_calcular_planilla"
        )
        self.tabla_planilla: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_items_planilla"
        )
        self.lbl_resumen_planilla: QLabel = self._ui.findChild(QLabel, "lbl_resumen_planilla")

        # 4. Control Legal: Multas (Art. 375) y Variaciones de Obra (Arts. 87-89)
        self.spin_obligacion: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_obligacion_incumplida"
        )
        self.spin_dias_retraso: QSpinBox = self._ui.findChild(QSpinBox, "spin_dias_retraso")
        self.btn_calcular_multa: QPushButton = self._ui.findChild(
            QPushButton, "btn_calcular_multa_losncp"
        )
        self.lbl_resultado_multa: QLabel = self._ui.findChild(QLabel, "lbl_resultado_multa")

        self.spin_contrato_principal: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_contrato_principal"
        )
        self.spin_dif_cantidades: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_dif_cantidades"
        )
        self.spin_ordenes_trabajo: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_ordenes_trabajo"
        )
        self.spin_complementarios: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_complementarios"
        )
        self.btn_validar_variaciones: QPushButton = self._ui.findChild(
            QPushButton, "btn_validar_variaciones"
        )
        self.lbl_resultado_variaciones: QLabel = self._ui.findChild(
            QLabel, "lbl_resultado_variaciones"
        )

        self._insertar_controles_planilla()
        self._configurar_tablas()
        self._cargar_demos()
        self._conectar_senales()
        self.recalcular()
        self.recalcular_cuadrilla()
        self.recalcular_planilla()
        self.validar_variaciones_obra()
        self._datos_de_ejemplo = True

    def _configurar_tablas(self) -> None:
        self.tabla.setColumnCount(7)
        self.tabla.setHorizontalHeaderLabels(
            [
                "Término",
                "Descripción del Componente",
                "Costo Directo (USD)",
                "Coeficiente Bi",
                "Índice Base I0",
                "Índice Actual I1",
                "Aporte Fr",
            ]
        )
        self.tabla.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        self.tabla_cuadrilla.setColumnCount(5)
        self.tabla_cuadrilla.setHorizontalHeaderLabels(
            ["Categoría Mano de Obra", "Salario Ley", "Salario Efectivo", "Costo Directo (USD)", "Coeficiente"]
        )
        self.tabla_cuadrilla.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.Stretch
        )

        self.tabla_planilla.setColumnCount(5)
        self.tabla_planilla.setHorizontalHeaderLabels(
            ["Código", "Descripción del Rubro", "Cant. Ejecutada", "Precio Unit. (USD)", "Subtotal (USD)"]
        )
        self.tabla_planilla.horizontalHeader().setSectionResizeMode(
            1, QHeaderView.ResizeMode.Stretch
        )

    def _cargar_demos(self) -> None:
        datos_formula = [
            ("B", "Mano de Obra (Cuadrilla Tipo)", "28000.00", "100.0000", "106.5000"),
            ("C", "Cemento Portland", "22000.00", "150.0000", "162.0000"),
            ("D", "Acero en barras", "19000.00", "210.0000", "225.0000"),
            ("E", "Equipo y maquinaria", "16000.00", "180.0000", "189.0000"),
            ("X", "Componentes varios (IPC)", "15000.00", "112.0000", "116.4800"),
        ]
        self._poblar_tabla_formula(datos_formula)

        datos_cuad = [
            ("Maestro Mayor (Estr. C1)", "520.00", "4.90", "8000.00"),
            ("Albañil / Fierrero (Estr. D2)", "460.00", "4.25", "12000.00"),
            ("Peón (Estr. E2)", "450.00", "3.95", "8000.00"),
        ]
        self.tabla_cuadrilla.setRowCount(len(datos_cuad))
        for i, (cat, sl, se, cd) in enumerate(datos_cuad):
            self.tabla_cuadrilla.setItem(i, 0, QTableWidgetItem(cat))
            self.tabla_cuadrilla.setItem(i, 1, QTableWidgetItem(sl))
            self.tabla_cuadrilla.setItem(i, 2, QTableWidgetItem(se))
            self.tabla_cuadrilla.setItem(i, 3, QTableWidgetItem(cd))
            self.tabla_cuadrilla.setItem(i, 4, QTableWidgetItem("0.000"))

        datos_plan = [
            ("PRE-001", "Replanteo y nivelación", "250.00", "2.22"),
            ("HOR-210", "Hormigón simple f'c=210 kg/cm2", "25.00", "84.00"),
            ("ACE-4200", "Acero de refuerzo fy=4200 kg/cm2", "1500.00", "2.11"),
        ]
        self.tabla_planilla.setRowCount(len(datos_plan))
        for i, (cod, desc, cant, pu) in enumerate(datos_plan):
            self.tabla_planilla.setItem(i, 0, QTableWidgetItem(cod))
            self.tabla_planilla.setItem(i, 1, QTableWidgetItem(desc))
            self.tabla_planilla.setItem(i, 2, QTableWidgetItem(cant))
            self.tabla_planilla.setItem(i, 3, QTableWidgetItem(pu))
            self.tabla_planilla.setItem(i, 4, QTableWidgetItem("0.00"))

    def _poblar_tabla_formula(self, filas: list[tuple[str, str, str, str, str]]) -> None:
        self.tabla.setRowCount(len(filas))
        for i, (term, desc, costo, i0, i1) in enumerate(filas):
            self.tabla.setItem(i, 0, QTableWidgetItem(term))
            self.tabla.setItem(i, 1, QTableWidgetItem(desc))
            self.tabla.setItem(i, 2, QTableWidgetItem(costo))
            self.tabla.setItem(i, 3, QTableWidgetItem("0.000"))
            self.tabla.setItem(i, 4, QTableWidgetItem(i0))
            self.tabla.setItem(i, 5, QTableWidgetItem(i1))
            self.tabla.setItem(i, 6, QTableWidgetItem("0.000000"))

    def _insertar_controles_planilla(self) -> None:
        """Añade el selector de planilla y el botón de creación a la barra del diseño."""
        self.spin_planilla = QSpinBox(self)
        self.spin_planilla.setRange(1, 999)
        self.spin_planilla.setValue(1)
        self.spin_planilla.setPrefix("Planilla ")
        self.btn_nueva_planilla = QPushButton("Nueva planilla", self)
        barra = self._ui.findChild(QHBoxLayout, "barra_planilla")
        if barra is not None:
            barra.insertWidget(0, self.btn_nueva_planilla)
            barra.insertWidget(0, self.spin_planilla)

    @property
    def numero_planilla(self) -> int:
        """Número de la planilla activa en la interfaz."""
        return self.spin_planilla.value()

    def limpiar_planilla(self) -> None:
        """Vacía la tabla y deja la cabecera en valores neutros."""
        self.tabla_planilla.setRowCount(0)
        self.spin_anticipo.setValue(0.0)
        self.lbl_resumen_planilla.setText(
            "Planilla vacía. Registre rubros para liquidarla."
        )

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
        self.tabla.itemChanged.connect(self._marcar_editado)
        self.spin_planilla.valueChanged.connect(self.planilla_cambiada.emit)
        self.btn_nueva_planilla.clicked.connect(lambda: self.planilla_nueva.emit())
        self.spin_p0.valueChanged.connect(self.recalcular)
        self.btn_generar_pres.clicked.connect(self.generar_desde_presupuesto)
        self.btn_calcular_cuad.clicked.connect(self.recalcular_cuadrilla)
        self.btn_calcular_planilla.clicked.connect(self.recalcular_planilla)
        self.spin_anticipo.valueChanged.connect(self.recalcular_planilla)
        self.spin_multa.valueChanged.connect(self.recalcular_planilla)
        self.combo_estado_reajuste.currentTextChanged.connect(self.recalcular_planilla)
        self.btn_calcular_multa.clicked.connect(self.calcular_y_aplicar_multa)
        self.btn_validar_variaciones.clicked.connect(self.validar_variaciones_obra)

    @staticmethod
    def _dec(item: QTableWidgetItem | None, defecto: Decimal) -> Decimal:
        if item is None:
            return defecto
        try:
            return Decimal(item.text().strip().replace(",", "."))
        except InvalidOperation:
            return defecto

    def generar_desde_presupuesto(self) -> bool:
        """Genera términos B (MO), C (MAT), D (EQ), X (TR/otros) desde el desglose del Presupuesto."""
        if self._obtener_desglose is None:
            return False
        recursos = self._obtener_desglose()
        if not recursos:
            return False

        totales_grupo: dict[str, Decimal] = {"MO": Decimal("0"), "MAT": Decimal("0"), "EQ": Decimal("0"), "TR": Decimal("0")}
        for r in recursos:
            if r.grupo in totales_grupo:
                totales_grupo[r.grupo] += r.costo_total
            else:
                totales_grupo["TR"] += r.costo_total

        filas: list[tuple[str, str, str, str, str]] = []
        mapeo = [
            ("B", "Mano de Obra (desde Presupuesto)", totales_grupo["MO"]),
            ("C", "Materiales Principales (desde Presupuesto)", totales_grupo["MAT"]),
            ("D", "Equipos y Maquinaria (desde Presupuesto)", totales_grupo["EQ"]),
            ("X", "Transporte y Componentes Varios", totales_grupo["TR"]),
        ]
        for term, desc, monto in mapeo:
            if monto > Decimal("0"):
                filas.append((term, desc, f"{monto:.2f}", "100.0000", "105.0000"))
        if not filas:
            return False
        self._poblar_tabla_formula(filas)
        self.recalcular()
        return True

    def terminos_entrada(self) -> list[TerminoFormulaEntrada]:
        """Extrae de la tabla los términos de la fórmula con su costo directo actual."""
        terminos: list[TerminoFormulaEntrada] = []
        for i in range(self.tabla.rowCount()):
            term = (
                self.tabla.item(i, 0).text().strip() if self.tabla.item(i, 0) else f"T{i+1}"
            )
            desc = self.tabla.item(i, 1).text().strip() if self.tabla.item(i, 1) else ""
            costo = max(Decimal("0"), self._dec(self.tabla.item(i, 2), Decimal("0")))
            terminos.append(TerminoFormulaEntrada(term, desc, costo))
        return terminos

    def cargar_formula_desde_bd(
        self,
        terminos: list[TerminoFormulaEntrada],
        coeficientes: list[Decimal],
    ) -> None:
        """Repuebla la tabla de la fórmula con los términos guardados del proyecto.

        Conserva los índices I0/I1 que el usuario ya hubiera escrito cuando la
        cantidad de filas coincide; en caso contrario usa 100 como base neutra.
        """
        indices_previos: list[tuple[str, str]] = []
        for i in range(self.tabla.rowCount()):
            i0 = self.tabla.item(i, 4).text() if self.tabla.item(i, 4) else "100.0000"
            i1 = self.tabla.item(i, 5).text() if self.tabla.item(i, 5) else "100.0000"
            indices_previos.append((i0, i1))

        filas: list[tuple[str, str, str, str, str]] = []
        for i, termino in enumerate(terminos):
            i0, i1 = indices_previos[i] if i < len(indices_previos) else ("100.0000", "100.0000")
            filas.append((termino.termino, termino.descripcion, f"{termino.costo_directo:.2f}", i0, i1))
        self._poblar_tabla_formula(filas)
        self.recalcular()

    def recalcular(self) -> ResultadoReajuste:
        """Normaliza los coeficientes Bi y calcula el factor Fr y reajuste neto."""
        entradas_formula: list[TerminoFormulaEntrada] = []
        indices_fila: list[tuple[Decimal, Decimal]] = []

        for i in range(self.tabla.rowCount()):
            term = self.tabla.item(i, 0).text().strip() if self.tabla.item(i, 0) else f"T{i+1}"
            desc = self.tabla.item(i, 1).text().strip() if self.tabla.item(i, 1) else ""
            costo = max(Decimal("0"), self._dec(self.tabla.item(i, 2), Decimal("0")))
            i0 = self._dec(self.tabla.item(i, 4), Decimal("1"))
            i1 = self._dec(self.tabla.item(i, 5), Decimal("1"))
            if i0 <= Decimal("0"):
                i0 = Decimal("1")
            entradas_formula.append(TerminoFormulaEntrada(term, desc, costo))
            indices_fila.append((i0, max(Decimal("0"), i1)))

        formula = calcular_coeficientes_polinomica(
            entradas_formula, decimales=3, termino_ajuste="X"
        )
        self._ultima_formula = formula
        terminos_reajuste = [
            TerminoReajusteEntrada(t.termino, t.coeficiente, i0, i1)
            for t, (i0, i1) in zip(formula.terminos, indices_fila)
        ]
        reajuste = calcular_reajuste_precios(
            valor_planilla_base=Decimal(f"{self.spin_p0.value():.2f}"),
            terminos=terminos_reajuste,
        )
        self._ultimo_reajuste = reajuste

        for i, term_calc in enumerate(formula.terminos):
            self.tabla.setItem(i, 3, QTableWidgetItem(f"{term_calc.coeficiente:.3f}"))
            aporte = reajuste.detalle_terminos.get(term_calc.termino, Decimal("0"))
            self.tabla.setItem(i, 6, QTableWidgetItem(f"{aporte:.6f}"))

        self.lbl_suma.setText(f"Σ Coeficientes: {formula.suma_coeficientes:.3f}")
        self.lbl_fr.setText(f"Factor Fr: {reajuste.factor_reajuste:.6f}")
        self.lbl_pr.setText(f"Valor Reajustado Pr: {reajuste.valor_reajustado:.2f} USD")
        self.lbl_r.setText(f"Reajuste Neto R: {reajuste.monto_reajuste:.2f} USD")
        return reajuste

    def recalcular_cuadrilla(self) -> ResultadoCuadrillaTipo:
        """Calcula coeficientes de la Cuadrilla Tipo (término B) verificando Σ = 1.000."""
        entradas: list[CategoriaCuadrillaEntrada] = []
        for i in range(self.tabla_cuadrilla.rowCount()):
            cat = self.tabla_cuadrilla.item(i, 0).text().strip() if self.tabla_cuadrilla.item(i, 0) else f"Cat {i+1}"
            sl = self._dec(self.tabla_cuadrilla.item(i, 1), Decimal("0"))
            se = self._dec(self.tabla_cuadrilla.item(i, 2), Decimal("0"))
            cd = max(Decimal("0"), self._dec(self.tabla_cuadrilla.item(i, 3), Decimal("0")))
            entradas.append(CategoriaCuadrillaEntrada(cat, cd, sl, se))

        res = calcular_cuadrilla_tipo(entradas, decimales=3)
        self._ultima_cuadrilla = res
        for i, c in enumerate(res.categorias):
            self.tabla_cuadrilla.setItem(i, 4, QTableWidgetItem(f"{c.coeficiente:.3f}"))
        self.lbl_suma_cuad.setText(
            f"Σ Cuadrilla Tipo: {res.suma_coeficientes:.3f} | Total MO: {res.costo_directo_total_mo:.2f} USD"
        )
        return res

    def datos_planilla(self) -> tuple[list[tuple[str, Decimal, Decimal]], Decimal, str]:
        """Extrae de la tabla los ítems, el anticipo y el estado de la planilla."""
        items: list[tuple[str, Decimal, Decimal]] = []
        for i in range(self.tabla_planilla.rowCount()):
            codigo = (
                self.tabla_planilla.item(i, 0).text().strip()
                if self.tabla_planilla.item(i, 0)
                else f"R{i+1}"
            )
            cantidad = max(
                Decimal("0"), self._dec(self.tabla_planilla.item(i, 2), Decimal("0"))
            )
            precio = max(
                Decimal("0"), self._dec(self.tabla_planilla.item(i, 3), Decimal("0"))
            )
            items.append((codigo, cantidad, precio))
        return (
            items,
            Decimal(f"{self.spin_anticipo.value():.2f}"),
            self.combo_estado_reajuste.currentText(),
        )

    def cargar_planilla_desde_bd(self, planilla: PlanillaCargada) -> None:
        """Repuebla la tabla y la cabecera con una planilla guardada."""
        self.spin_planilla.blockSignals(True)
        self.spin_planilla.setValue(planilla.numero)
        self.spin_planilla.blockSignals(False)
        self._datos_de_ejemplo = False
        self.tabla_planilla.setRowCount(0)
        for indice, (codigo, descripcion, cantidad, precio) in enumerate(planilla.items):
            self.tabla_planilla.insertRow(indice)
            self.tabla_planilla.setItem(indice, 0, QTableWidgetItem(codigo))
            self.tabla_planilla.setItem(indice, 1, QTableWidgetItem(descripcion))
            self.tabla_planilla.setItem(indice, 2, QTableWidgetItem(f"{cantidad:.2f}"))
            self.tabla_planilla.setItem(indice, 3, QTableWidgetItem(f"{precio:.2f}"))
            self.tabla_planilla.setItem(
                indice, 4, QTableWidgetItem(f"{(cantidad * precio):.2f}")
            )
        self.spin_anticipo.setValue(float(planilla.porcentaje_anticipo))
        posicion = self.combo_estado_reajuste.findText(planilla.estado_reajuste)
        if posicion >= 0:
            self.combo_estado_reajuste.setCurrentIndex(posicion)
        self.recalcular_planilla()

    def recalcular_planilla(self) -> ResultadoPlanillaNormativa:
        """Liquida la planilla con P0 neto de anticipo (RGLOSNCP Arts. 382/388/389)."""
        items: list[ItemPlanillaEntrada] = []
        for i in range(self.tabla_planilla.rowCount()):
            cod = self.tabla_planilla.item(i, 0).text().strip() if self.tabla_planilla.item(i, 0) else f"R{i+1}"
            desc = self.tabla_planilla.item(i, 1).text().strip() if self.tabla_planilla.item(i, 1) else ""
            cant = max(Decimal("0"), self._dec(self.tabla_planilla.item(i, 2), Decimal("0")))
            pu = max(Decimal("0"), self._dec(self.tabla_planilla.item(i, 3), Decimal("0")))
            items.append(ItemPlanillaEntrada(cod, desc, cant, pu))
            self.tabla_planilla.setItem(i, 4, QTableWidgetItem(f"{(cant * pu):.2f}"))

        fr = self._ultimo_reajuste.factor_reajuste if self._ultimo_reajuste else Decimal("1")
        estado = self.combo_estado_reajuste.currentText()
        otros_desc = [
            DescuentoEntrada(
                "Multas / Retenciones",
                monto_fijo=Decimal(f"{self.spin_multa.value():.2f}"),
            ),
        ]
        res = calcular_planilla_normativa(
            items=items,
            porcentaje_anticipo=Decimal(f"{self.spin_anticipo.value():.2f}"),
            factor_reajuste=fr,
            estado_reajuste=estado,  # type: ignore[arg-type]
            otros_descuentos=otros_desc,
        )
        self._ultima_planilla = res
        self.lbl_resumen_planilla.setText(
            f"Ejecutado: {res.subtotal_ejecutado:.2f} | "
            f"Amort. Anticipo: {res.amortizacion_anticipo:.2f} | "
            f"P0 Neto: {res.valor_base_p0:.2f} | "
            f"Reajuste ({res.estado_reajuste}, Fr={res.factor_reajuste:.4f}): {res.valor_reajuste:.2f} | "
            f"LÍQUIDO A PAGAR: {res.liquido_a_pagar:.2f} USD"
        )
        return res

    def calcular_y_aplicar_multa(self) -> ResultadoMulta:
        """Calcula multa 1×1.000 sobre obligación incumplida (Art. 375) y la traslada a planilla."""
        res = calcular_multa_contractual(
            monto_obligacion_incumplida=Decimal(f"{self.spin_obligacion.value():.2f}"),
            dias_retraso=self.spin_dias_retraso.value(),
        )
        self.lbl_resultado_multa.setText(
            f"Multa (1×1.000 × {res.dias_retraso} d): {res.monto_multa:.2f} USD"
        )
        self.spin_multa.setValue(float(res.monto_multa))
        return res

    def validar_variaciones_obra(self) -> ResultadoVariacionesObra:
        """Evalúa topes legales 5% / 2% / 8% / 15% / 35% (LOSNCP Arts. 87-89, RGL Art. 387)."""
        res = evaluar_variaciones_obra(
            monto_contrato_principal=Decimal(f"{max(0.01, self.spin_contrato_principal.value()):.2f}"),
            monto_diferencia_cantidades=Decimal(f"{self.spin_dif_cantidades.value():.2f}"),
            monto_ordenes_trabajo=Decimal(f"{self.spin_ordenes_trabajo.value():.2f}"),
            monto_contratos_complementarios=Decimal(f"{self.spin_complementarios.value():.2f}"),
        )
        self._ultimas_variaciones = res
        if res.alertas:
            texto_estado = "ALERTA NORMATIVA: " + " | ".join(res.alertas)
        else:
            texto_estado = (
                f"Conforme LOSNCP: Dif. Cant. {res.pct_diferencia_cantidades:.2f}% (≤5%), "
                f"Órdenes Trab. {res.pct_ordenes_trabajo:.2f}% (≤2%), "
                f"Complementarios {res.pct_contratos_complementarios:.2f}% (≤8%), "
                f"Acumulado {res.pct_total_variaciones:.2f}% (≤15%)."
            )
        self.lbl_resultado_variaciones.setText(texto_estado)
        return res

    @property
    def ultima_formula(self) -> ResultadoFormulaPolinomica | None:
        return self._ultima_formula

    @property
    def ultimo_reajuste(self) -> ResultadoReajuste | None:
        return self._ultimo_reajuste

    @property
    def ultima_cuadrilla(self) -> ResultadoCuadrillaTipo | None:
        return self._ultima_cuadrilla

    @property
    def ultima_planilla(self) -> ResultadoPlanillaNormativa | None:
        return self._ultima_planilla

    @property
    def ultimas_variaciones(self) -> ResultadoVariacionesObra | None:
        return self._ultimas_variaciones

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
