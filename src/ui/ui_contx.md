---
proyecto: SISPRU
tipo: contexto_tecnico
archivo: src/ui/
temas: [pyside6, qt6, qt_designer, ui, qthread, matplotlib, modulos]
generado: 2026-12-04
---
# `src/ui/` — Contexto Técnico de la Interfaz Gráfica PySide6 (Qt6)

> Interfaz modular híbrida `.ui` (Qt Designer) + controladores Python (`QWidget` puros) sobre PySide6 (Qt6).

**Ruta**: `src/ui/` y `src/aplicacion.py`  
**Dependencias**: `PySide6 6.12.1`, `matplotlib.backends.backend_qtagg`, `src/nucleo/`, `src/datos/`

## Arquitectura UI

```mermaid
flowchart TD
    APP["src/aplicacion.py\nVentanaPrincipalSispru\n(ventana_principal.ui)"]
    APP --> T0["ModuloProyectosWidget\n(modulo_proyectos.ui)"]
    APP --> T0B["ModuloBasePreciosWidget\n(modulo_base_precios.ui)"]
    APP --> T0C["ModuloAuxiliaresWidget\n(modulo_auxiliares.ui)"]
    APP --> T1["ModuloApuWidget\n(modulo_apu.ui)"]
    APP --> T2["ModuloPresupuestoWidget\n(modulo_presupuesto.ui)"]
    APP --> T3["ModuloCronogramaWidget\n(modulo_cronograma.ui + Curva S)"]
    APP --> T4["ModuloReajusteWidget\n(modulo_reajuste.ui)"]
    APP --> T5["ModuloIndicesWidget\n(modulo_indices.ui + QThread)"]
```

## Invariantes Críticos
- Todos los diseños viven en `src/ui/disenos/*.ui` y se cargan dinámicamente con `QUiLoader` (`src/ui/cargador_ui.py`), permitiendo editarlos visualmente en Qt Designer sin recompilar.
- **Re-emparentamiento de `QAction` al usar `QUiLoader` con `QMainWindow`**: buscar las `QAction` en `ventana_ui.findChild(QAction, ...)` y llamar `accion.setParent(self)` antes de `ventana_ui.deleteLater()`.
- Cada módulo es un `QWidget` puro con señal `cerrado = Signal()`.
- El **Centro de Ayuda** (`dialogo_ayuda.ui` + `dialogo_ayuda.py` + `contenido_ayuda.py`) se abre con `F1` o `Ayuda → Manual de Usuario y Guía de Uso...` de forma no modal y contextual a la pestaña activa.
- Nunca se llama `plt.close()` en figuras embebidas (`FigureCanvasQTAgg`); siempre `fig.clear()` + `canvas.draw_idle()`.
- La importación de `Indices.pro` se ejecuta en `HiloMigracionIndices(QThread)`.

## Checklist de Regresión
- [ ] `pytest pruebas/test_ui_pyside6.py pruebas/test_fase11b_datos_y_terminologia.py pruebas/test_fase11c_ui_y_reportes_normativos.py` aprueba 100 % con `pytest-qt`.
- [ ] Todos los `objectName` de los `.ui` coinciden con las referencias `findChild`.
- [ ] Pestañas, menús y formularios siguen el glosario ecuatoriano de SISPRU (`docs/referencias_normativas/md/02_glosario_terminologia_ecuador_sispru.md`).

## Actualización 2026-12-05

- Etiquetas descriptivas de grupos (`Equipo`, `Mano de obra`, «Materiales»…) en
  combos y tablas, conservando el código como dato (`itemData`).
- Protección de datos de ejemplo: `datos_de_ejemplo` en los cuatro módulos;
  `Ctrl+S` no escribe contenido ficticio. Acción explícita **Usar datos de ejemplo
  como reales** en el menú Archivo.
- Planillas múltiples: selector «Planilla N» y botón **Nueva planilla** insertados
  por código en `barra_planilla` (sin tocar el `.ui`).
- Menú Archivo: **Abrir plantillas de reportes**, **Exportar proyecto…**,
  **Importar proyecto…**. Menú Reportes: **Guía de reportes**.
- Icono de ventana cargado desde `iconos/sispru.ico`.
- **Paleta de comandos `Ctrl+K`** (`src/ui/paleta_comandos.py`): filtra y devuelve
  el comando; la ventana lo ejecuta. Incluye navegación a las 8 pestañas.
- Barra de estado con **proyecto · disciplina** y estado de guardado, actualizada
  al cambiar de proyecto o de disciplina.
