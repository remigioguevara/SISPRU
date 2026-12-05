"""Módulo PySide6 para Presupuesto Jerárquico Editable y Desglose Consolidado de Recursos."""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Callable

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtWidgets import (
    QComboBox,
    QDoubleSpinBox,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTreeWidget,
    QTreeWidgetItem,
    QWidget,
)
from sqlalchemy import Engine

from src.datos.repositorios import (
    cargar_apu_por_id,
    listar_apus,
    listar_apus_por_disciplina,
)
from src.nucleo.apu import calcular_apu
from src.nucleo.presupuesto import (
    CapituloCalculado,
    CapituloEntrada,
    ItemPresupuestoEntrada,
    RecursoConsolidado,
    ResultadoPresupuesto,
    calcular_desglose_recursos,
    calcular_presupuesto,
)
from src.ui.cargador_ui import cargar_ui_en_widget
from src.ui.modulos.presupuesto_vistas import (
    configurar_vistas_presupuesto,
    poblar_arbol_capitulos,
    poblar_tabla_desglose,
)
from src.ui.validacion_visual import marcar_celda_arbol, motivo_decimal


class ModuloPresupuestoWidget(QWidget):
    """Editor jerárquico de presupuesto conectado a la Base Maestra y al desglose de recursos."""

    cerrado = Signal()

    def __init__(
        self,
        motor: Engine | None = None,
        obtener_base_id: Callable[[], int] | None = None,
        obtener_disciplina: Callable[[], str] | None = None,
        padre: QWidget | None = None,
    ) -> None:
        super().__init__(padre)
        self._motor = motor
        self._obtener_base_id = obtener_base_id
        self._obtener_disciplina = obtener_disciplina
        self._capitulos_entrada: list[CapituloEntrada] = []
        self._ultimo_resultado: ResultadoPresupuesto | None = None
        self._ultimo_desglose: list[RecursoConsolidado] = []
        self._bloqueando_arbol = False

        self._ui = cargar_ui_en_widget("modulo_presupuesto.ui", self)

        self.spin_indirectos: QDoubleSpinBox = self._ui.findChild(
            QDoubleSpinBox, "spin_indirectos_pres"
        )
        self.spin_iva: QDoubleSpinBox = self._ui.findChild(QDoubleSpinBox, "spin_iva_pres")
        self.btn_nuevo_cap: QPushButton = self._ui.findChild(
            QPushButton, "btn_nuevo_capitulo_pres"
        )
        self.btn_nuevo_subcap: QPushButton = self._ui.findChild(
            QPushButton, "btn_nuevo_subcapitulo_pres"
        )
        self.btn_insertar_base: QPushButton = self._ui.findChild(
            QPushButton, "btn_insertar_desde_base_pres"
        )
        self.btn_agregar_rubro: QPushButton = self._ui.findChild(
            QPushButton, "btn_agregar_rubro_pres"
        )
        self.btn_eliminar_nodo: QPushButton = self._ui.findChild(
            QPushButton, "btn_eliminar_nodo_pres"
        )
        self.btn_recalcular: QPushButton = self._ui.findChild(QPushButton, "btn_recalcular_pres")
        self.arbol: QTreeWidget = self._ui.findChild(QTreeWidget, "arbol_presupuesto")

        self.combo_filtro_desglose: QComboBox = self._ui.findChild(
            QComboBox, "combo_filtro_desglose"
        )
        self.tabla_desglose: QTableWidget = self._ui.findChild(
            QTableWidget, "tabla_desglose_recursos"
        )

        self.lbl_directo: QLabel = self._ui.findChild(QLabel, "lbl_total_directo_pres")
        self.lbl_subtotal: QLabel = self._ui.findChild(QLabel, "lbl_subtotal_obra_pres")
        self.lbl_iva: QLabel = self._ui.findChild(QLabel, "lbl_iva_valor_pres")
        self.lbl_total: QLabel = self._ui.findChild(QLabel, "lbl_total_general_pres")

        self._configurar_vistas()
        self._conectar_senales()
        self._cargar_presupuesto_demo()
        self.recalcular()
        self._datos_de_ejemplo = True

    def _configurar_vistas(self) -> None:
        configurar_vistas_presupuesto(self.arbol, self.tabla_desglose)

    def _conectar_senales(self) -> None:
        self.spin_indirectos.valueChanged.connect(self.recalcular)
        self.spin_iva.valueChanged.connect(self.recalcular)
        self.btn_recalcular.clicked.connect(self.recalcular)
        self.btn_nuevo_cap.clicked.connect(self.agregar_capitulo_dialogo)
        self.btn_nuevo_subcap.clicked.connect(self.agregar_subcapitulo_dialogo)
        self.btn_insertar_base.clicked.connect(self.insertar_apu_desde_base_dialogo)
        self.btn_agregar_rubro.clicked.connect(self._agregar_rubro_ejemplo)
        self.btn_eliminar_nodo.clicked.connect(self.eliminar_nodo_seleccionado)
        self.arbol.itemChanged.connect(self._al_editar_item_arbol)
        self.arbol.itemChanged.connect(self._marcar_editado)
        self.spin_indirectos.valueChanged.connect(self._marcar_editado)
        self.spin_iva.valueChanged.connect(self._marcar_editado)
        self.btn_nuevo_cap.clicked.connect(self._marcar_editado)
        self.btn_nuevo_subcap.clicked.connect(self._marcar_editado)
        self.btn_insertar_base.clicked.connect(self._marcar_editado)
        self.btn_agregar_rubro.clicked.connect(self._marcar_editado)
        self.btn_eliminar_nodo.clicked.connect(self._marcar_editado)
        self.combo_filtro_desglose.currentTextChanged.connect(self._refrescar_tabla_desglose)

    def _marcar_editado(self, *_args) -> None:
        """Marca que el presupuesto ya no es solo el ejemplo inicial."""
        self._datos_de_ejemplo = False

    @property
    def datos_de_ejemplo(self) -> bool:
        """Indica si el árbol solo contiene el ejemplo inicial."""
        return getattr(self, "_datos_de_ejemplo", False)

    def aceptar_como_real(self) -> None:
        """Marca el contenido actual como dato real para que pueda guardarse."""
        self._datos_de_ejemplo = False

    def _cargar_presupuesto_demo(self) -> None:
        self._capitulos_entrada = [
            CapituloEntrada(
                codigo="01",
                descripcion="OBRAS PRELIMINARES Y CIMENTACIÓN",
                items=[
                    ItemPresupuestoEntrada(
                        "PRE-001", "1.1", "Replanteo y nivelación", "m2", Decimal("250.00"), Decimal("1.85")
                    ),
                    ItemPresupuestoEntrada(
                        "HOR-210", "1.2", "Hormigón simple f'c=210 kg/cm2", "m3", Decimal("45.00"), Decimal("70.00")
                    ),
                    ItemPresupuestoEntrada(
                        "ACE-4200", "1.3", "Acero de refuerzo fy=4200 kg/cm2", "kg", Decimal("3200.00"), Decimal("1.76")
                    ),
                ],
            )
        ]

    # ------------------------------------------------------------------
    # CRUD DE CAPÍTULOS, SUBCAPÍTULOS Y RUBROS
    # ------------------------------------------------------------------

    def agregar_capitulo(self, codigo: str, descripcion: str) -> None:
        """Agrega un capítulo raíz nuevo al presupuesto."""
        self._capitulos_entrada.append(
            CapituloEntrada(codigo=codigo.strip(), descripcion=descripcion.strip())
        )
        self.recalcular()

    def agregar_capitulo_dialogo(self) -> None:
        nombre, ok = QInputDialog.getText(
            self, "Nuevo Capítulo", "Descripción del nuevo capítulo (ej. ACABADOS):"
        )
        if ok and nombre.strip():
            codigo = f"{len(self._capitulos_entrada) + 1:02d}"
            self.agregar_capitulo(codigo, nombre.strip().upper())

    def agregar_subcapitulo(self, indice_cap_raiz: int, codigo: str, descripcion: str) -> None:
        """Agrega un subcapítulo dentro del capítulo raíz indicado."""
        if not (0 <= indice_cap_raiz < len(self._capitulos_entrada)):
            return
        cap = self._capitulos_entrada[indice_cap_raiz]
        nuevos_subs = list(cap.subcapitulos) + [
            CapituloEntrada(codigo=codigo.strip(), descripcion=descripcion.strip())
        ]
        self._capitulos_entrada[indice_cap_raiz] = CapituloEntrada(
            codigo=cap.codigo,
            descripcion=cap.descripcion,
            items=cap.items,
            subcapitulos=nuevos_subs,
        )
        self.recalcular()

    def agregar_subcapitulo_dialogo(self) -> None:
        if not self._capitulos_entrada:
            return
        nombre, ok = QInputDialog.getText(
            self, "Nuevo Subcapítulo", "Descripción del subcapítulo:"
        )
        if not ok or not nombre.strip():
            return
        idx_cap = self._indice_capitulo_raiz_actual()
        cap = self._capitulos_entrada[idx_cap]
        codigo = f"{cap.codigo}.{len(cap.subcapitulos) + 1:02d}"
        self.agregar_subcapitulo(idx_cap, codigo, nombre.strip().upper())

    def insertar_rubro_en_capitulo(
        self, indice_cap_raiz: int, item: ItemPresupuestoEntrada
    ) -> None:
        """Inserta un rubro dentro del capítulo raíz especificado y recalcula."""
        if not self._capitulos_entrada:
            self.agregar_capitulo("01", "CAPÍTULO GENERAL")
            indice_cap_raiz = 0
        cap = self._capitulos_entrada[indice_cap_raiz]
        nuevos_items = list(cap.items) + [item]
        self._capitulos_entrada[indice_cap_raiz] = CapituloEntrada(
            codigo=cap.codigo,
            descripcion=cap.descripcion,
            items=nuevos_items,
            subcapitulos=cap.subcapitulos,
        )
        self.recalcular()

    def apus_disponibles_para_insertar(self) -> list:
        """APUs de la base activa visibles para la disciplina del proyecto."""
        if self._motor is None or self._obtener_base_id is None:
            return []
        disciplina = self._obtener_disciplina() if self._obtener_disciplina else None
        return listar_apus_por_disciplina(
            self._motor, self._obtener_base_id(), disciplina
        )

    def insertar_apu_desde_base_dialogo(self) -> None:
        """Permite elegir un APU de la Base de Precios Maestra e insertarlo como rubro."""
        if self._motor is None or self._obtener_base_id is None:
            QMessageBox.information(
                self, "Base no conectada", "No hay una base de precios SQLite vinculada."
            )
            return
        apus = self.apus_disponibles_para_insertar()
        if not apus:
            QMessageBox.information(
                self,
                "Biblioteca vacía",
                "Guarde al menos un APU en la Base de Precios (Ctrl+S) antes de insertarlo.",
            )
            return
        opciones = [f"{a.codigo} — {a.descripcion} ({a.unidad}) [{a.costo_directo:.2f} USD]" for a in apus]
        elegido, ok = QInputDialog.getItem(
            self, "Insertar Rubro desde Base Maestra", "Seleccione el APU:", opciones, 0, False
        )
        if not ok:
            return
        idx_elegido = opciones.index(elegido)
        apu_res = apus[idx_elegido]
        cantidad, ok_cant = QInputDialog.getDouble(
            self, "Cantidad de Obra", f"Cantidad ({apu_res.unidad}):", 10.0, 0.0, 1e9, 2
        )
        if not ok_cant:
            return
        idx_cap = self._indice_capitulo_raiz_actual()
        num_item = len(self._capitulos_entrada[idx_cap].items) + 1
        self.insertar_rubro_en_capitulo(
            idx_cap,
            ItemPresupuestoEntrada(
                codigo=apu_res.codigo,
                item=f"{idx_cap + 1}.{num_item}",
                descripcion=apu_res.descripcion,
                unidad=apu_res.unidad,
                cantidad=Decimal(f"{cantidad:.4f}"),
                costo_directo_unitario=apu_res.costo_directo,
            ),
        )

    def _agregar_rubro_ejemplo(self) -> None:
        if not self._capitulos_entrada:
            self._cargar_presupuesto_demo()
        idx_cap = self._indice_capitulo_raiz_actual()
        cap0 = self._capitulos_entrada[idx_cap]
        nuevo_num = len(cap0.items) + 1
        self.insertar_rubro_en_capitulo(
            idx_cap,
            ItemPresupuestoEntrada(
                codigo=f"RUB-{nuevo_num:03d}",
                item=f"{idx_cap + 1}.{nuevo_num}",
                descripcion=f"Rubro adicional #{nuevo_num}",
                unidad="u",
                cantidad=Decimal("10.00"),
                costo_directo_unitario=Decimal("25.00"),
            ),
        )

    def eliminar_nodo_seleccionado(self) -> None:
        """Elimina el capítulo raíz o rubro actualmente seleccionado en el árbol."""
        actual = self.arbol.currentItem()
        if actual is None:
            return
        meta = actual.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(meta, tuple):
            return
        tipo = meta[0]
        if tipo == "CAP_RAIZ":
            idx = meta[1]
            if 0 <= idx < len(self._capitulos_entrada):
                self._capitulos_entrada.pop(idx)
                self.recalcular()
        elif tipo == "ITEM_RAIZ":
            idx_cap, idx_item = meta[1], meta[2]
            if 0 <= idx_cap < len(self._capitulos_entrada):
                cap = self._capitulos_entrada[idx_cap]
                items_n = [it for i, it in enumerate(cap.items) if i != idx_item]
                self._capitulos_entrada[idx_cap] = CapituloEntrada(
                    cap.codigo, cap.descripcion, items_n, cap.subcapitulos
                )
                self.recalcular()

    def _indice_capitulo_raiz_actual(self) -> int:
        actual = self.arbol.currentItem()
        while actual is not None and actual.parent() is not None:
            actual = actual.parent()
        if actual is not None:
            idx = self.arbol.indexOfTopLevelItem(actual)
            if 0 <= idx < len(self._capitulos_entrada):
                return idx
        return 0

    def _al_editar_item_arbol(self, nodo: QTreeWidgetItem, columna: int) -> None:
        if self._bloqueando_arbol or columna != 3:
            return
        meta = nodo.data(0, Qt.ItemDataRole.UserRole)
        if not isinstance(meta, tuple) or meta[0] != "ITEM_RAIZ":
            return
        idx_cap, idx_item = meta[1], meta[2]
        motivo = motivo_decimal(nodo.text(3))
        previo = self._bloqueando_arbol
        self._bloqueando_arbol = True
        marcar_celda_arbol(nodo, 3, motivo is None, motivo or "")
        self._bloqueando_arbol = previo
        if motivo is not None:
            return
        nueva_cant = max(Decimal("0"), Decimal(nodo.text(3).strip().replace(",", ".")))
        cap = self._capitulos_entrada[idx_cap]
        it = cap.items[idx_item]
        items_n = list(cap.items)
        items_n[idx_item] = ItemPresupuestoEntrada(
            it.codigo, it.item, it.descripcion, it.unidad, nueva_cant, it.costo_directo_unitario, it.apu
        )
        self._capitulos_entrada[idx_cap] = CapituloEntrada(
            cap.codigo, cap.descripcion, items_n, cap.subcapitulos
        )
        # Reconstruir el árbol dentro de la señal que emite el propio ítem puede
        # borrar el emisor y abortar Qt. Se difiere al siguiente ciclo.
        QTimer.singleShot(0, self.recalcular)

    # ------------------------------------------------------------------
    # CÁLCULO, ÁRBOL Y DESGLOSE CONSOLIDADO DE RECURSOS
    # ------------------------------------------------------------------

    def _enriquecer_con_apus_bd(self, caps: list[CapituloEntrada]) -> list[CapituloEntrada]:
        """Adjunta el ResultadoApu desde SQLite a cada rubro cuyo código exista en Base Maestra."""
        if self._motor is None or self._obtener_base_id is None:
            return caps
        base_id = self._obtener_base_id()
        mapa_id = {a.codigo: a.id for a in listar_apus(self._motor, base_id)}
        cache_apu = {}

        def _proc_cap(c: CapituloEntrada) -> CapituloEntrada:
            items_e: list[ItemPresupuestoEntrada] = []
            for it in c.items:
                apu_obj = it.apu
                if apu_obj is None and it.codigo in mapa_id:
                    if it.codigo not in cache_apu:
                        datos = cargar_apu_por_id(self._motor, mapa_id[it.codigo])  # type: ignore[arg-type]
                        if datos is not None:
                            cod, desc, und, lineas = datos
                            cache_apu[it.codigo] = calcular_apu(cod, desc, und, lineas)
                    apu_obj = cache_apu.get(it.codigo)
                items_e.append(
                    ItemPresupuestoEntrada(
                        it.codigo,
                        it.item,
                        it.descripcion,
                        it.unidad,
                        it.cantidad,
                        it.costo_directo_unitario,
                        apu_obj,
                    )
                )
            return CapituloEntrada(
                c.codigo, c.descripcion, items_e, [_proc_cap(s) for s in c.subcapitulos]
            )

        return [_proc_cap(c) for c in caps]

    def _refrescar_tabla_desglose(self) -> None:
        poblar_tabla_desglose(
            self.tabla_desglose,
            self._ultimo_desglose,
            self.combo_filtro_desglose.currentText(),
        )

    def recalcular(self) -> ResultadoPresupuesto:
        """Recalcula el árbol de presupuesto, totales globales y desglose de recursos."""
        caps_enriquecidos = self._enriquecer_con_apus_bd(self._capitulos_entrada)
        resultado = calcular_presupuesto(
            caps_enriquecidos,
            porcentaje_indirectos=Decimal(f"{self.spin_indirectos.value():.4f}"),
            porcentaje_iva=Decimal(f"{self.spin_iva.value():.4f}"),
        )
        self._ultimo_resultado = resultado
        self._ultimo_desglose = calcular_desglose_recursos(caps_enriquecidos)

        self._bloqueando_arbol = True
        poblar_arbol_capitulos(self.arbol, resultado.capitulos)
        self._bloqueando_arbol = False

        self._refrescar_tabla_desglose()

        self.lbl_directo.setText(f"Costo Directo: {resultado.total_directo:.2f} USD")
        self.lbl_subtotal.setText(f"Subtotal Obra: {resultado.subtotal_obra:.2f} USD")
        self.lbl_iva.setText(
            f"IVA ({resultado.porcentaje_iva:.2f}%): {resultado.valor_iva:.2f} USD"
        )
        self.lbl_total.setText(f"TOTAL GENERAL: {resultado.total_general:.2f} USD")
        return resultado

    @property
    def ultimo_resultado(self) -> ResultadoPresupuesto | None:
        return self._ultimo_resultado

    @property
    def ultimo_desglose(self) -> list[RecursoConsolidado]:
        return list(self._ultimo_desglose)

    @property
    def capitulos_entrada(self) -> list[CapituloEntrada]:
        return list(self._capitulos_entrada)

    def cargar_datos(
        self, capitulos: list[CapituloEntrada], porcentaje_indirectos: Decimal | None = None
    ) -> ResultadoPresupuesto:
        """Carga capítulos y porcentaje de indirectos desde SQLite o Excel."""
        self._capitulos_entrada = list(capitulos)
        if porcentaje_indirectos is not None:
            self.spin_indirectos.setValue(float(porcentaje_indirectos))
        resultado = self.recalcular()
        self._datos_de_ejemplo = False
        return resultado

    def closeEvent(self, event) -> None:  # noqa: N802
        self.cerrado.emit()
        super().closeEvent(event)
