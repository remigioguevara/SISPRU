"""Punto de entrada principal de la aplicación de escritorio SISPRU (PySide6 / Qt6)."""

from __future__ import annotations

import sys
from decimal import Decimal
from pathlib import Path
from typing import Callable

from PySide6.QtCore import QFile, QIODevice, QThread, QUrl, Signal
from PySide6.QtGui import QAction, QDesktopServices, QIcon
from PySide6.QtUiTools import QUiLoader
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QLabel,
    QMainWindow,
    QMenu,
    QMessageBox,
    QTabWidget,
)
from sqlalchemy import Engine

from src.datos.conexion import inicializar_base_datos, respaldar_base_datos
from src.datos.importador_excel import (
    ResultadoImportacionExcel,
    ResultadoImportacionIpco,
    generar_plantilla_excel_importacion,
    generar_plantilla_ipco_inec,
    importar_excel_a_sqlite,
    importar_indices_ipco_inec,
)
from src.datos.portabilidad import (
    ErrorPortabilidad,
    exportar_proyecto,
    importar_proyecto,
)
from src.datos.semillas import importar_semillas
from src.datos.repositorios import (
    cargar_apu_por_id,
    cargar_cronograma_de_bd,
    cargar_formula_de_bd,
    cargar_planilla_de_bd,
    cargar_presupuesto_de_bd,
    cargar_ultimo_apu,
    disciplina_de_proyecto,
    guardar_apu_en_bd,
    guardar_cronograma_en_bd,
    guardar_formula_en_bd,
    guardar_planilla_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
    listar_disciplinas,
    listar_numeros_planilla,
    listar_proyectos,
    obtener_o_crear_proyecto_default,
    siguiente_numero_planilla,
)
from src.reportes import (
    exportar_apu_excel,
    exportar_cronograma_excel,
    exportar_presupuesto_excel,
    exportar_reajuste_excel,
    generar_pdf_apu,
    generar_pdf_cronograma,
    generar_pdf_presupuesto,
)
from src.nucleo.disciplinas import validar_unidad
from src.nucleo.reajuste import evaluar_procedimiento_obra
from src.ui.cargador_ui import DIRECTORIO_DISENOS
from src.ui.modulos.contenido_ayuda import MAPA_PESTANA_A_TEMA
from src.ui.modulos.dialogo_ayuda import DialogoAyudaSispru
from src.ui.modulos.modulo_apu import ModuloApuWidget
from src.ui.modulos.modulo_auxiliares import ModuloAuxiliaresWidget
from src.ui.modulos.modulo_base_precios import ModuloBasePreciosWidget
from src.ui.modulos.modulo_cronograma import ModuloCronogramaWidget
from src.ui.modulos.modulo_indices import ModuloIndicesWidget
from src.ui.modulos.modulo_presupuesto import ModuloPresupuestoWidget
from src.ui.modulos.modulo_proyectos import ModuloProyectosWidget
from src.ui.asistente_proyecto import AsistenteProyecto
from src.ui.modulos.modulo_reajuste import ModuloReajusteWidget
from src.ui.paleta_comandos import Comando, DialogoPaletaComandos

RUTA_BD_POR_DEFECTO = Path(__file__).resolve().parent.parent / "datos" / "sispru.sqlite"
RUTA_ICONO = Path(__file__).resolve().parent.parent / "iconos" / "sispru.ico"


class HiloTareaFondo(QThread):
    """Ejecuta operaciones de E/S (PDF, Excel, importación) sin bloquear la interfaz Qt6."""

    completado = Signal(object)
    error = Signal(str)

    def __init__(self, tarea: Callable[[], object], padre: QMainWindow | None = None) -> None:
        super().__init__(padre)
        self._tarea = tarea

    def run(self) -> None:
        try:
            resultado = self._tarea()
            self.completado.emit(resultado)
        except Exception as exc:
            self.error.emit(str(exc))


class VentanaPrincipalSispru(QMainWindow):
    """Ventana principal de SISPRU con gestión multi-proyecto, Base Maestra, reportes y ayuda."""

    def __init__(
        self, motor: Engine | None = None, ruta_bd: Path | str = RUTA_BD_POR_DEFECTO
    ) -> None:
        super().__init__()
        if RUTA_ICONO.exists():
            self.setWindowIcon(QIcon(str(RUTA_ICONO)))
        self._motor_propio = motor is None
        if motor is None:
            respaldar_base_datos(ruta_bd)
            self._motor = inicializar_base_datos(ruta_bd)
        else:
            self._motor = motor
        self._proyecto_activo_id: int = obtener_o_crear_proyecto_default(self._motor)
        self._nombre_proyecto_activo: str = "Proyecto Principal SISPRU"
        self._hilo_fondo: HiloTareaFondo | None = None
        self._dialogo_ayuda: DialogoAyudaSispru | None = None

        self._cargar_diseno_principal()
        self._inicializar_modulos()
        self._conectar_menu()
        self.recargar_desde_bd()

    def _obtener_accion(self, ventana_ui: QMainWindow, nombre: str) -> QAction:
        """Recupera una QAction del QMainWindow cargado por QUiLoader y la re-emparenta a self."""
        accion = ventana_ui.findChild(QAction, nombre)
        if accion is None:
            raise RuntimeError(f"No se encontró la acción '{nombre}' en ventana_principal.ui")
        accion.setParent(self)
        return accion

    def _cargar_diseno_principal(self) -> None:
        ruta_ui = DIRECTORIO_DISENOS / "ventana_principal.ui"
        archivo = QFile(str(ruta_ui))
        if not archivo.open(QIODevice.OpenModeFlag.ReadOnly):
            raise OSError(f"No se pudo abrir {ruta_ui}")
        try:
            cargador = QUiLoader()
            ventana_ui = cargador.load(archivo)
        finally:
            archivo.close()

        if not isinstance(ventana_ui, QMainWindow):
            raise RuntimeError("ventana_principal.ui debe tener un QMainWindow raíz.")

        self.setWindowTitle(ventana_ui.windowTitle())
        self.resize(ventana_ui.size())

        self.accion_guardar = self._obtener_accion(ventana_ui, "accion_guardar_bd")
        self.accion_importar_excel = self._obtener_accion(ventana_ui, "accion_importar_excel")
        self.accion_plantilla_excel = self._obtener_accion(ventana_ui, "accion_plantilla_excel")
        self.accion_importar_ipco = self._obtener_accion(
            ventana_ui, "accion_importar_ipco_inec"
        )
        self.accion_plantilla_ipco = self._obtener_accion(
            ventana_ui, "accion_plantilla_ipco_inec"
        )
        self.accion_importar = self._obtener_accion(ventana_ui, "accion_importar_indices")
        self.accion_salir = self._obtener_accion(ventana_ui, "accion_salir")
        self.accion_manual = self._obtener_accion(ventana_ui, "accion_manual_usuario")
        self.accion_acerca = self._obtener_accion(ventana_ui, "accion_acerca_de")

        self.accion_apu_pdf = self._obtener_accion(ventana_ui, "accion_exportar_apu_pdf")
        self.accion_apu_excel = self._obtener_accion(ventana_ui, "accion_exportar_apu_excel")
        self.accion_pres_pdf = self._obtener_accion(ventana_ui, "accion_exportar_pres_pdf")
        self.accion_pres_excel = self._obtener_accion(ventana_ui, "accion_exportar_pres_excel")
        self.accion_cron_pdf = self._obtener_accion(ventana_ui, "accion_exportar_cron_pdf")
        self.accion_cron_excel = self._obtener_accion(ventana_ui, "accion_exportar_cron_excel")
        self.accion_reajuste_excel = self._obtener_accion(
            ventana_ui, "accion_exportar_reajuste_excel"
        )

        widget_central = ventana_ui.takeCentralWidget()
        self.setCentralWidget(widget_central)
        self.setMenuBar(ventana_ui.menuBar())
        self.setStatusBar(ventana_ui.statusBar())
        ventana_ui.deleteLater()

        self.pestanas: QTabWidget = self.centralWidget().findChild(
            QTabWidget, "pestanas_principales"
        )

    def _inicializar_modulos(self) -> None:
        self.mod_proyectos = ModuloProyectosWidget(self._motor, self)
        self.mod_base_precios = ModuloBasePreciosWidget(self._motor, self)
        self.mod_auxiliares = ModuloAuxiliaresWidget(
            self._motor, lambda: self.mod_base_precios.base_activa_id, self
        )
        self.mod_apu = ModuloApuWidget(self)
        self.mod_presupuesto = ModuloPresupuestoWidget(
            self._motor,
            lambda: self.mod_base_precios.base_activa_id,
            obtener_disciplina=self._disciplina_activa,
            padre=self,
        )
        self.mod_cronograma = ModuloCronogramaWidget(self)
        self.mod_reajuste = ModuloReajusteWidget(
            lambda: self.mod_presupuesto.ultimo_desglose, self
        )
        self.mod_reajuste.planilla_cambiada.connect(self._cambiar_numero_planilla)
        self.mod_reajuste.planilla_nueva.connect(self._nueva_planilla)
        self.mod_indices = ModuloIndicesWidget(self._motor, self)

        self.pestanas.addTab(self.mod_proyectos, "1. Proyectos y Procesos")
        self.pestanas.addTab(self.mod_base_precios, "2. Catálogo Maestro de Precios")
        self.pestanas.addTab(
            self.mod_auxiliares, "3. Cálculos Auxiliares (Equipo, Mano de Obra, Transporte)"
        )
        self.pestanas.addTab(self.mod_apu, "4. Análisis de Precios Unitarios (APU)")
        self.pestanas.addTab(self.mod_presupuesto, "5. Presupuesto Referencial / Oferta")
        self.pestanas.addTab(self.mod_cronograma, "6. Cronograma Valorado y Curva S")
        self.pestanas.addTab(self.mod_reajuste, "7. Fórmula Polinómica y Planillas")
        self.pestanas.addTab(self.mod_indices, "8. Índices INEC (IPCO / IPC)")

        self.mod_proyectos.proyecto_activado.connect(self.cambiar_proyecto_activo)
        self.mod_base_precios.apu_seleccionado.connect(self.abrir_apu_en_editor)
        self.mod_auxiliares.recurso_actualizado.connect(self._al_actualizar_recurso_auxiliar)

        self.statusBar().showMessage(
            "SISPRU listo — Ctrl+S guarda en SQLite | Ctrl+K abre comandos | F1 abre el Manual"
        )
        self._lbl_contexto = QLabel("")
        self._lbl_guardado = QLabel("Sin cambios")
        self.statusBar().addPermanentWidget(self._lbl_contexto)
        self.statusBar().addPermanentWidget(self._lbl_guardado)
        self._actualizar_contexto_estado()
        self.mod_proyectos.combo_disciplina.currentIndexChanged.connect(
            self._actualizar_contexto_estado
        )

    def _al_actualizar_recurso_auxiliar(self, codigo: str) -> None:
        self.mod_base_precios.recargar_contenido_base()
        self.statusBar().showMessage(
            f"Recurso '{codigo}' actualizado desde Cuadros Auxiliares en la Base de Precios."
        )

    def _conectar_menu(self) -> None:
        self.accion_guardar.triggered.connect(self.guardar_todo_en_bd)
        self.accion_importar_excel.triggered.connect(self._importar_desde_excel_dialogo)
        self.accion_plantilla_excel.triggered.connect(self._generar_plantilla_excel_dialogo)
        self.accion_importar_ipco.triggered.connect(self._importar_ipco_inec_dialogo)
        self.accion_plantilla_ipco.triggered.connect(self._generar_plantilla_ipco_dialogo)
        self.accion_importar.triggered.connect(self._ir_a_importar_indices)
        self.accion_salir.triggered.connect(self.close)
        self.accion_manual.triggered.connect(self.abrir_ayuda_contextual)
        self.accion_acerca.triggered.connect(self._mostrar_acerca_de)

        self.accion_paleta = QAction("Paleta de comandos", self)
        self.accion_paleta.setShortcut("Ctrl+K")
        self.accion_paleta.triggered.connect(self.abrir_paleta_comandos)
        menu_ayuda = self.findChild(QMenu, "menu_ayuda")
        if menu_ayuda is not None:
            menu_ayuda.addAction(self.accion_paleta)

        self.accion_aceptar_ejemplo = QAction("Usar datos de ejemplo como reales", self)
        self.accion_aceptar_ejemplo.triggered.connect(self.aceptar_datos_de_ejemplo)
        self.accion_plantillas = QAction("Abrir plantillas de reportes", self)
        self.accion_plantillas.triggered.connect(self._abrir_plantillas_reportes)
        menus = self.menuBar().actions()
        if menus:
            menu_archivo = menus[0].menu()
            if menu_archivo is not None:
                menu_archivo.addAction(self.accion_aceptar_ejemplo)
                menu_archivo.addAction(self.accion_plantillas)

        self.accion_exportar_proyecto = QAction("Exportar proyecto…", self)
        self.accion_exportar_proyecto.triggered.connect(self._exportar_proyecto_dialogo)
        self.accion_importar_proyecto = QAction("Importar proyecto…", self)
        self.accion_importar_proyecto.triggered.connect(self._importar_proyecto_dialogo)
        self.accion_cargar_semillas = QAction("Cargar semillas de rubros…", self)
        self.accion_cargar_semillas.triggered.connect(self._cargar_semillas)
        self.accion_proyecto_guiado = QAction("Nuevo proyecto guiado…", self)
        self.accion_proyecto_guiado.triggered.connect(self._nuevo_proyecto_guiado)
        if menus:
            menu_archivo = menus[0].menu()
            if menu_archivo is not None:
                menu_archivo.addSeparator()
                menu_archivo.addAction(self.accion_proyecto_guiado)
                menu_archivo.addAction(self.accion_exportar_proyecto)
                menu_archivo.addAction(self.accion_importar_proyecto)
                menu_archivo.addAction(self.accion_cargar_semillas)

        self.accion_guia_reportes = QAction("Guía de reportes", self)
        self.accion_guia_reportes.triggered.connect(
            lambda: self.abrir_ayuda_tema("reportes")
        )
        menu_reportes = self.findChild(QMenu, "menu_reportes")
        if menu_reportes is not None:
            menu_reportes.addAction(self.accion_guia_reportes)

        self.accion_apu_pdf.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar APU a PDF",
                "APU.pdf",
                "Documentos PDF (*.pdf)",
                self.mod_apu.recalcular,
                generar_pdf_apu,
            )
        )
        self.accion_apu_excel.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar APU a Excel",
                "APU.xlsx",
                "Libros de Excel (*.xlsx)",
                self.mod_apu.recalcular,
                exportar_apu_excel,
            )
        )
        self.accion_pres_pdf.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar Presupuesto a PDF",
                "Presupuesto.pdf",
                "Documentos PDF (*.pdf)",
                self.mod_presupuesto.recalcular,
                lambda datos, ruta: generar_pdf_presupuesto(
                    datos,
                    self._nombre_proyecto_activo,
                    ruta,
                    disciplina=self._disciplina_activa(),
                ),
            )
        )
        self.accion_pres_excel.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar Presupuesto a Excel",
                "Presupuesto.xlsx",
                "Libros de Excel (*.xlsx)",
                lambda: (
                    self.mod_presupuesto.recalcular(),
                    self.mod_presupuesto.ultimo_desglose,
                ),
                lambda paquete, ruta: exportar_presupuesto_excel(
                    paquete[0],
                    self._nombre_proyecto_activo,
                    ruta,
                    recursos_consolidados=paquete[1],
                ),
            )
        )
        self.accion_cron_pdf.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar Cronograma y Curva S a PDF",
                "Cronograma_CurvaS.pdf",
                "Documentos PDF (*.pdf)",
                self.mod_cronograma.recalcular,
                lambda datos, ruta: generar_pdf_cronograma(
                    datos, self._nombre_proyecto_activo, ruta
                ),
            )
        )
        self.accion_cron_excel.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar Cronograma a Excel",
                "Cronograma.xlsx",
                "Libros de Excel (*.xlsx)",
                self.mod_cronograma.recalcular,
                lambda datos, ruta: exportar_cronograma_excel(
                    datos, self._nombre_proyecto_activo, ruta
                ),
            )
        )
        self.accion_reajuste_excel.triggered.connect(
            lambda: self._exportar_con_datos(
                "Exportar Fórmula Polinómica a Excel",
                "Formula_Polinomica.xlsx",
                "Libros de Excel (*.xlsx)",
                lambda: (
                    self.mod_reajuste.recalcular(),
                    self.mod_reajuste.ultima_formula,
                ),
                lambda paquete, ruta: exportar_reajuste_excel(
                    paquete[1],
                    paquete[0],
                    self._nombre_proyecto_activo,
                    ruta,
                ),
            )
        )

    def cambiar_proyecto_activo(self, proyecto_id: int, nombre: str) -> None:
        """Cambia el proyecto activo y recarga presupuesto, cronograma y fórmula."""
        self._proyecto_activo_id = proyecto_id
        self._nombre_proyecto_activo = nombre
        self.setWindowTitle(f"SISPRU — {nombre}")
        self._cargar_datos_proyecto_activo()
        self.pestanas.setCurrentWidget(self.mod_presupuesto)
        self.statusBar().showMessage(f"Proyecto activo cambiado a: {nombre}")

    def abrir_apu_en_editor(self, apu_id: int) -> None:
        """Carga un APU desde la Biblioteca de la Base Maestra hacia el Editor de APU."""
        datos = cargar_apu_por_id(self._motor, apu_id)
        if datos is None:
            return
        cod, desc, und, lineas = datos
        self.mod_apu.cargar_datos(cod, desc, und, lineas)
        self.pestanas.setCurrentWidget(self.mod_apu)
        self.statusBar().showMessage(f"Editando APU '{cod}' desde Base de Precios.")

    def guardar_todo_en_bd(self) -> None:
        """Persiste APU, presupuesto, cronograma y fórmula del proyecto activo.

        Los módulos que siguen mostrando datos de ejemplo no se guardan: así una
        pulsación de Ctrl+S sin editar nada no escribe cifras ficticias.
        """
        guardo_apu = not self.mod_apu.datos_de_ejemplo
        guardo_presupuesto = not self.mod_presupuesto.datos_de_ejemplo
        res_apu = self.mod_apu.recalcular()
        aviso_unidad = validar_unidad(
            self._disciplina_activa(), self.mod_apu.entrada_unidad.text()
        )
        if guardo_apu:
            guardar_apu_en_bd(
                self._motor, res_apu, base_id=self.mod_base_precios.base_activa_id
            )
        if guardo_presupuesto:
            guardar_presupuesto_en_bd(
                self._motor,
                self.mod_presupuesto.capitulos_entrada,
                Decimal(f"{self.mod_presupuesto.spin_indirectos.value():.4f}"),
                proyecto_id=self._proyecto_activo_id,
            )

        actividades_cron, enlaces_cron = self.mod_cronograma.actividades_entrada()
        guardo_cronograma = not self.mod_cronograma.datos_de_ejemplo
        if guardo_cronograma:
            guardar_cronograma_en_bd(
                self._motor,
                self.mod_cronograma.fecha_inicio.date().toPython(),
                actividades_cron,
                proyecto_id=self._proyecto_activo_id,
                enlaces=enlaces_cron,
            )

        # La bandera debe leerse antes de recalcular: recalcular escribe celdas y
        # eso marcaría el módulo como editado por el usuario.
        guardo_formula = not self.mod_reajuste.datos_de_ejemplo
        self.mod_reajuste.recalcular()
        formula = self.mod_reajuste.ultima_formula
        if guardo_formula and formula is not None:
            guardar_formula_en_bd(
                self._motor,
                self.mod_reajuste.terminos_entrada(),
                [termino.coeficiente for termino in formula.terminos],
                proyecto_id=self._proyecto_activo_id,
            )

        if guardo_formula:
            items_planilla, anticipo, estado_planilla = self.mod_reajuste.datos_planilla()
            liquidacion = self.mod_reajuste.recalcular_planilla()
            descuentos_planilla: list[tuple[str, Decimal, Decimal]] = []
            monto_multa = Decimal(f"{self.mod_reajuste.spin_multa.value():.2f}")
            if monto_multa > Decimal("0"):
                descuentos_planilla.append(
                    ("Multas / Retenciones", Decimal("0"), monto_multa)
                )
            guardar_planilla_en_bd(
                self._motor,
                self.mod_reajuste.numero_planilla,
                items_planilla,
                proyecto_id=self._proyecto_activo_id,
                descripcion=f"Planilla {self.mod_reajuste.numero_planilla}",
                porcentaje_anticipo=anticipo,
                estado_reajuste=estado_planilla,
                valor_ejecutado=liquidacion.subtotal_ejecutado,
                valor_reajuste=liquidacion.valor_reajuste,
                valor_base_p0=liquidacion.valor_base_p0,
                descuentos=descuentos_planilla,
            )

        self.mod_base_precios.recargar_contenido_base()
        self._lbl_guardado.setText("Guardado")

        aviso_demo = (
            ""
            if (
                guardo_apu
                and guardo_presupuesto
                and guardo_cronograma
                and guardo_formula
            )
            else " (los datos de ejemplo no se guardaron)"
        )
        texto_unidad = f" Aviso: {aviso_unidad}" if aviso_unidad else ""
        presupuesto = self.mod_presupuesto.ultimo_resultado
        if presupuesto is not None:
            evaluacion = evaluar_procedimiento_obra(presupuesto.total_general)
            if evaluacion.requiere_desagregacion_tecnologica:
                QMessageBox.information(
                    self,
                    "Desagregación Tecnológica (LOSNCP Art. 71)",
                    "\n".join(evaluacion.observaciones),
                )
            self.statusBar().showMessage(
                "Guardado en SQLite: APU, presupuesto, cronograma y fórmula de "
                f"'{self._nombre_proyecto_activo}'. Procedimiento: "
                f"{evaluacion.procedimiento_sugerido}.{aviso_demo}{texto_unidad}"
            )
        else:
            self.statusBar().showMessage(
                "Guardado en SQLite: APU, presupuesto, cronograma y fórmula de "
                f"'{self._nombre_proyecto_activo}'.{aviso_demo}{texto_unidad}"
            )

    def aceptar_datos_de_ejemplo(self) -> None:
        """Marca los datos de ejemplo como reales para que Ctrl+S los guarde.

        Es la acción explícita que exige la protección: sin ella, guardar no
        escribe contenido de ejemplo en la base.
        """
        for modulo in (
            self.mod_apu,
            self.mod_presupuesto,
            self.mod_cronograma,
            self.mod_reajuste,
        ):
            modulo.aceptar_como_real()
        self.statusBar().showMessage(
            "Datos de ejemplo marcados como reales; se guardarán con Ctrl+S."
        )

    def recargar_desde_bd(self) -> None:
        """Carga en los módulos el último APU y los datos del proyecto activo."""
        self.mod_proyectos.recargar()
        self.mod_base_precios.recargar_bases()

        apu_bd = cargar_ultimo_apu(self._motor)
        if apu_bd is not None:
            cod, desc, und, lineas = apu_bd
            self.mod_apu.cargar_datos(cod, desc, und, lineas)

        self._cargar_datos_proyecto_activo()

    def _actualizar_contexto_estado(self, *_args) -> None:
        """Muestra proyecto y disciplina en la barra de estado."""
        self._lbl_contexto.setText(
            f"{self._nombre_proyecto_activo} · {self._disciplina_activa()}"
        )

    def _comandos_disponibles(self) -> list[Comando]:
        """Catálogo de acciones para la paleta Ctrl+K."""
        comandos = [
            Comando("Guardar todo", "Archivo", "Ctrl+S", self.guardar_todo_en_bd),
            Comando(
                "Nuevo proyecto guiado",
                "Archivo",
                "",
                self._nuevo_proyecto_guiado,
            ),
            Comando(
                "Importar desde Excel",
                "Archivo",
                "",
                self.accion_importar_excel.trigger,
            ),
            Comando(
                "Guardar plantilla de importación",
                "Archivo",
                "",
                self.accion_plantilla_excel.trigger,
            ),
            Comando("Cargar semillas de rubros", "Archivo", "", self._cargar_semillas),
            Comando(
                "Exportar proyecto",
                "Archivo",
                "",
                self._exportar_proyecto_dialogo,
            ),
            Comando(
                "Importar proyecto",
                "Archivo",
                "",
                self._importar_proyecto_dialogo,
            ),
            Comando(
                "Abrir plantillas de reportes",
                "Archivo",
                "",
                self._abrir_plantillas_reportes,
            ),
            Comando(
                "Exportar presupuesto a PDF",
                "Reportes",
                "",
                self.accion_pres_pdf.trigger,
            ),
            Comando(
                "Exportar presupuesto a Excel",
                "Reportes",
                "",
                self.accion_pres_excel.trigger,
            ),
            Comando("Exportar APU a PDF", "Reportes", "", self.accion_apu_pdf.trigger),
            Comando(
                "Exportar APU a Excel",
                "Reportes",
                "",
                self.accion_apu_excel.trigger,
            ),
            Comando(
                "Exportar cronograma a PDF",
                "Reportes",
                "",
                self.accion_cron_pdf.trigger,
            ),
            Comando(
                "Exportar cronograma a Excel",
                "Reportes",
                "",
                self.accion_cron_excel.trigger,
            ),
            Comando(
                "Exportar fórmula a Excel",
                "Reportes",
                "",
                self.accion_reajuste_excel.trigger,
            ),
            Comando(
                "Abrir ayuda contextual",
                "Ayuda",
                "F1",
                self.abrir_ayuda_contextual,
            ),
            Comando(
                "Guía de reportes",
                "Ayuda",
                "",
                lambda: self.abrir_ayuda_tema("reportes"),
            ),
        ]
        for indice in range(self.pestanas.count()):
            comandos.append(
                Comando(
                    f"Ir a {self.pestanas.tabText(indice)}",
                    "Navegación",
                    "",
                    lambda posicion=indice: self.pestanas.setCurrentIndex(posicion),
                )
            )
        return comandos

    def abrir_paleta_comandos(self) -> None:
        """Abre la paleta Ctrl+K y ejecuta el comando elegido."""
        dialogo = DialogoPaletaComandos(self, self._comandos_disponibles())
        if not dialogo.exec():
            return
        comando = dialogo.comando_seleccionado()
        if comando is not None:
            comando.accion()

    def _disciplina_activa(self) -> str:
        """Disciplina del proyecto activo, según el selector de proyectos."""
        return self.mod_proyectos.combo_disciplina.currentData() or "CIVIL"

    def _cargar_datos_proyecto_activo(self) -> None:
        """Carga presupuesto, cronograma y fórmula del proyecto activo en sus módulos."""
        disciplina = disciplina_de_proyecto(self._motor, self._proyecto_activo_id)
        posicion = self.mod_proyectos.combo_disciplina.findData(disciplina)
        self.mod_proyectos.combo_disciplina.setCurrentIndex(
            posicion if posicion >= 0 else 0
        )

        pres_bd = cargar_presupuesto_de_bd(self._motor, proyecto_id=self._proyecto_activo_id)
        if pres_bd is not None:
            caps, ind = pres_bd
            self.mod_presupuesto.cargar_datos(caps, ind)

        cron_bd = cargar_cronograma_de_bd(self._motor, proyecto_id=self._proyecto_activo_id)
        if cron_bd is not None:
            fecha_cron, actividades_cron, enlaces_cron = cron_bd
            self.mod_cronograma.cargar_desde_bd(fecha_cron, actividades_cron, enlaces_cron)

        formula_bd = cargar_formula_de_bd(self._motor, proyecto_id=self._proyecto_activo_id)
        if formula_bd is not None:
            terminos_formula, coeficientes_formula = formula_bd
            self.mod_reajuste.cargar_formula_desde_bd(terminos_formula, coeficientes_formula)

        numeros_planilla = listar_numeros_planilla(
            self._motor, proyecto_id=self._proyecto_activo_id
        )
        if numeros_planilla:
            planilla_bd = cargar_planilla_de_bd(
                self._motor,
                numero=max(numeros_planilla),
                proyecto_id=self._proyecto_activo_id,
            )
            if planilla_bd is not None:
                self.mod_reajuste.cargar_planilla_desde_bd(planilla_bd)

        self._actualizar_contexto_estado()

    def _cambiar_numero_planilla(self, numero: int) -> None:
        """Carga la planilla indicada o deja el módulo vacío si aún no existe."""
        planilla = cargar_planilla_de_bd(
            self._motor, numero=numero, proyecto_id=self._proyecto_activo_id
        )
        if planilla is None:
            self.mod_reajuste.limpiar_planilla()
            self.statusBar().showMessage(
                f"Planilla {numero}: nueva, todavía sin guardar."
            )
            return
        self.mod_reajuste.cargar_planilla_desde_bd(planilla)
        self.statusBar().showMessage(f"Planilla {numero} cargada.")

    def _nueva_planilla(self) -> None:
        """Prepara el número de planilla libre siguiente."""
        siguiente = siguiente_numero_planilla(
            self._motor, proyecto_id=self._proyecto_activo_id
        )
        if siguiente == self.mod_reajuste.numero_planilla:
            self.mod_reajuste.limpiar_planilla()
        else:
            self.mod_reajuste.spin_planilla.setValue(siguiente)
        self.statusBar().showMessage(f"Planilla {siguiente}: lista para registrar.")

    def _exportar_proyecto_dialogo(self) -> None:
        """Exporta el proyecto activo a un archivo .sispru."""
        ruta_str, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar proyecto SISPRU",
            "proyecto.sispru",
            "Proyecto SISPRU (*.sispru)",
        )
        if not ruta_str:
            return
        try:
            destino = exportar_proyecto(
                self._motor, ruta_str, proyecto_id=self._proyecto_activo_id
            )
        except ErrorPortabilidad as exc:
            QMessageBox.critical(self, "No se pudo exportar", str(exc))
            return
        self.statusBar().showMessage(f"Proyecto exportado: {destino.name}")

    def _importar_proyecto_dialogo(self) -> None:
        """Importa un proyecto .sispru en una base limpia del proyecto actual."""
        ruta_str, _ = QFileDialog.getOpenFileName(
            self,
            "Importar proyecto SISPRU",
            "",
            "Proyecto SISPRU (*.sispru);;Todos los archivos (*.*)",
        )
        if not ruta_str:
            return
        try:
            nuevo_id = importar_proyecto(self._motor, ruta_str)
        except ErrorPortabilidad as exc:
            QMessageBox.critical(self, "No se pudo importar", str(exc))
            return
        self.mod_proyectos.recargar()
        self.cambiar_proyecto_activo(nuevo_id, f"Proyecto importado {nuevo_id}")
        self.statusBar().showMessage("Proyecto importado correctamente.")

    def _nuevo_proyecto_guiado(self) -> None:
        """Abre el asistente de tres pasos y crea el proyecto."""
        sugerido = f"PROY-{len(listar_proyectos(self._motor)) + 1:03d}"
        asistente = AsistenteProyecto(
            self, listar_disciplinas(self._motor), sugerido
        )
        if not asistente.exec():
            return
        datos = asistente.datos()
        try:
            proyecto_id = self.crear_proyecto_guiado(datos)
        except ValueError as exc:
            QMessageBox.warning(self, "No se pudo crear el proyecto", str(exc))
            return
        self.mod_proyectos.recargar()
        self.mod_base_precios.recargar_bases()
        self.cambiar_proyecto_activo(proyecto_id, str(datos["nombre"]))

    def crear_proyecto_guiado(self, datos: dict[str, object]) -> int:
        """Crea el proyecto desde el asistente; los datos ya vienen validados.

        Raises:
            ValueError: si faltan datos o el identificador ya existe.
        """
        identificador = str(datos.get("identificador", "")).strip()
        nombre = str(datos.get("nombre", "")).strip()
        if not identificador or not nombre:
            raise ValueError("El identificador y el nombre son obligatorios.")
        existentes = {proyecto.identificador for proyecto in listar_proyectos(self._motor)}
        if identificador in existentes:
            raise ValueError(
                f"Ya existe un proyecto con el identificador '{identificador}'."
            )
        proyecto_id = guardar_proyecto(
            self._motor,
            identificador=identificador,
            nombre=nombre,
            ubicacion=str(datos.get("ubicacion", "")),
            contratista=str(datos.get("contratista", "")),
            disciplina=str(datos.get("disciplina", "CIVIL")),
        )
        if bool(datos.get("cargar_semillas")):
            importar_semillas(self._motor)
        return proyecto_id

    def _cargar_semillas(self) -> None:
        """Carga los rubros típicos por disciplina en la base de precios."""
        respuesta = QMessageBox.question(
            self,
            "Cargar semillas de rubros",
            "Se agregarán o actualizarán los rubros típicos de obra civil, "
            "eléctrica y telecom en la base de precios.\n\n"
            "Los rubros existentes con el mismo código se actualizan, no se duplican."
            "\n\n¿Continuar?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
        )
        if respuesta != QMessageBox.StandardButton.Yes:
            return
        try:
            resultados = importar_semillas(self._motor)
        except (ValueError, FileNotFoundError) as exc:
            QMessageBox.critical(self, "No se pudieron cargar", str(exc))
            return
        total = sum(resultado.apus_importados for resultado in resultados)
        self.mod_base_precios.recargar_bases()
        self.mod_base_precios.recargar_apus()
        self.statusBar().showMessage(
            f"Semillas cargadas: {total} rubros en {len(resultados)} archivos."
        )
        QMessageBox.information(
            self,
            "Semillas cargadas",
            f"Se importaron {total} rubros típicos.\n"
            "Los rubros comunes quedaron visibles para las tres disciplinas.",
        )

    def _abrir_plantillas_reportes(self) -> None:
        """Abre en el explorador la carpeta de plantillas de reportes."""
        carpeta = Path(__file__).resolve().parent.parent / "recursos" / "plantillas"
        if carpeta.exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(carpeta)))

    def _respaldar_antes_de_importar(self) -> None:
        """Copia la base antes de una importación que puede escribir muchos datos."""
        try:
            ruta = self._motor.url.database
        except Exception:  # pragma: no cover - motor sin archivo asociado
            return
        if not ruta or str(ruta) == ":memory:":
            return
        respaldo = respaldar_base_datos(ruta)
        if respaldo is not None:
            self.statusBar().showMessage(
                f"Respaldo previo a la importación: {respaldo.name}"
            )

    def _generar_plantilla_excel_dialogo(self) -> None:
        self._exportar_con_dialogo(
            "Guardar Plantilla Excel de Importación",
            "Plantilla_SISPRU.xlsx",
            "Libros de Excel (*.xlsx)",
            generar_plantilla_excel_importacion,
        )

    def _importar_desde_excel_dialogo(self) -> None:
        ruta_str, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo Excel (.xlsx) para importar a SISPRU",
            "",
            "Libros de Excel (*.xlsx)",
        )
        if not ruta_str:
            return
        destino = Path(ruta_str)
        self._respaldar_antes_de_importar()
        self.statusBar().showMessage(f"Importando {destino.name} en segundo plano...")
        self._hilo_fondo = HiloTareaFondo(
            lambda: importar_excel_a_sqlite(destino, self._motor), self
        )
        self._hilo_fondo.completado.connect(self._al_completar_importacion_excel)
        self._hilo_fondo.error.connect(
            lambda err: QMessageBox.critical(self, "Error al importar Excel", err)
        )
        self._hilo_fondo.start()

    def _al_completar_importacion_excel(self, res: ResultadoImportacionExcel) -> None:
        self.recargar_desde_bd()
        if res.errores:
            detalle = "\n".join(res.errores[:12])
            if len(res.errores) > 12:
                detalle += f"\n… y {len(res.errores) - 12} más."
            QMessageBox.warning(
                self,
                "Importación con errores",
                f"{detalle}\n\nFilas rechazadas: {res.filas_rechazadas}.",
            )
        self.statusBar().showMessage(
            f"Excel importado: {res.apus_importados} APU, "
            f"{res.capitulos_importados} capítulos, {res.rubros_importados} rubros"
            + (f", {res.filas_rechazadas} filas rechazadas." if res.filas_rechazadas else ".")
        )

    def _generar_plantilla_ipco_dialogo(self) -> None:
        self._exportar_con_dialogo(
            "Guardar Plantilla IPCO INEC (.xlsx)",
            "Plantilla_IPCO_INEC_SISPRU.xlsx",
            "Libros de Excel (*.xlsx)",
            generar_plantilla_ipco_inec,
        )

    def _importar_ipco_inec_dialogo(self) -> None:
        ruta_str, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar Planilla IPCO / IPC INEC (.xlsx o .csv)",
            "",
            "Planillas INEC (*.xlsx *.xlsm *.csv);;Todos los archivos (*.*)",
        )
        if not ruta_str:
            return
        destino = Path(ruta_str)
        self._respaldar_antes_de_importar()
        self.statusBar().showMessage(f"Importando índices IPCO INEC desde {destino.name}...")
        self._hilo_fondo = HiloTareaFondo(
            lambda: importar_indices_ipco_inec(destino, self._motor), self
        )
        self._hilo_fondo.completado.connect(self._al_completar_importacion_ipco)
        self._hilo_fondo.error.connect(
            lambda err: QMessageBox.critical(self, "Error al importar IPCO INEC", err)
        )
        self._hilo_fondo.start()

    def _al_completar_importacion_ipco(self, res: ResultadoImportacionIpco) -> None:
        self.mod_indices.cargar_catalogo()
        self.pestanas.setCurrentWidget(self.mod_indices)
        self.statusBar().showMessage(
            f"IPCO INEC importado: {res.indices_procesados} índices y "
            f"{res.valores_mensuales_guardados} valores mensuales actualizados."
        )

    def abrir_ayuda_contextual(self) -> DialogoAyudaSispru:
        """Abre el Centro de Ayuda posicionado en el tema de la pestaña activa."""
        clave_tema = MAPA_PESTANA_A_TEMA.get(self.pestanas.currentIndex(), "introduccion")
        return self.abrir_ayuda_tema(clave_tema)

    def abrir_ayuda_tema(self, clave_tema: str) -> DialogoAyudaSispru:
        """Abre el Centro de Ayuda en el tema indicado."""
        if self._dialogo_ayuda is None:
            self._dialogo_ayuda = DialogoAyudaSispru(clave_tema, self)
        else:
            self._dialogo_ayuda.seleccionar_tema(clave_tema)

        self._dialogo_ayuda.show()
        self._dialogo_ayuda.raise_()
        self._dialogo_ayuda.activateWindow()
        return self._dialogo_ayuda

    def _exportar_con_dialogo(
        self,
        titulo: str,
        nombre_sugerido: str,
        filtro: str,
        fabricante: Callable[[Path], Path],
    ) -> None:
        ruta_str, _ = QFileDialog.getSaveFileName(self, titulo, nombre_sugerido, filtro)
        if not ruta_str:
            return
        destino = Path(ruta_str)
        self.statusBar().showMessage(f"Generando {destino.name} en segundo plano...")
        self._hilo_fondo = HiloTareaFondo(lambda: fabricante(destino), self)
        self._hilo_fondo.completado.connect(
            lambda r: self.statusBar().showMessage(f"Archivo generado correctamente: {r}")
        )
        self._hilo_fondo.error.connect(
            lambda err: QMessageBox.critical(self, "Error al exportar", err)
        )
        self._hilo_fondo.start()

    def _exportar_con_datos(
        self,
        titulo: str,
        nombre_sugerido: str,
        filtro: str,
        obtener_datos: Callable[[], object],
        escribir: Callable[[object, Path], object],
    ) -> None:
        """Exporta calculando en el hilo de la GUI y escribiendo en segundo plano.

        Los widgets Qt solo pueden tocarse desde el hilo principal: aquí se
        obtienen los datos —recálculo incluido— antes de lanzar el hilo, que se
        limita a generar el archivo con esos datos ya calculados.
        """
        if self._hilo_fondo is not None and self._hilo_fondo.isRunning():
            self.statusBar().showMessage(
                "Espere: hay una exportación o importación en curso."
            )
            return

        ruta_str, _ = QFileDialog.getSaveFileName(self, titulo, nombre_sugerido, filtro)
        if not ruta_str:
            return
        destino = Path(ruta_str)

        datos = obtener_datos()
        self.statusBar().showMessage(f"Generando {destino.name} en segundo plano...")
        self._hilo_fondo = HiloTareaFondo(lambda: escribir(datos, destino), self)
        self._hilo_fondo.completado.connect(
            lambda r: self.statusBar().showMessage(f"Archivo generado correctamente: {r}")
        )
        self._hilo_fondo.error.connect(
            lambda err: QMessageBox.critical(self, "Error al exportar", err)
        )
        self._hilo_fondo.start()

    def _ir_a_importar_indices(self) -> None:
        self.pestanas.setCurrentWidget(self.mod_indices)
        self.mod_indices.seleccionar_e_importar_pro()

    def _mostrar_acerca_de(self) -> None:
        QMessageBox.information(
            self,
            "Acerca de SISPRU",
            "SISPRU — Sistema de Presupuestos, APU, Cronograma Valorado y Reajuste de Precios (Ecuador).\n"
            "Alineado a LOSNCP / RGLOSNCP 2025–2026, CGE/MDT e índices IPCO/IPC del INEC.\n"
            "Python 3.11, PySide6 (Qt6), SQLite/SQLAlchemy 2.0, ReportLab y openpyxl.\n\n"
            "Use Ayuda → Manual de Usuario (o presione F1) para consultar la guía completa.",
        )

    def closeEvent(self, event) -> None:  # noqa: N802
        if self._hilo_fondo is not None and self._hilo_fondo.isRunning():
            self._hilo_fondo.wait(5000)
        if self._motor_propio:
            self._motor.dispose()
        super().closeEvent(event)


def main() -> int:
    """Inicia el bucle de eventos Qt6 de SISPRU."""
    app = QApplication(sys.argv)
    app.setApplicationName("SISPRU")
    if RUTA_ICONO.exists():
        app.setWindowIcon(QIcon(str(RUTA_ICONO)))
    ventana = VentanaPrincipalSispru()
    ventana.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
