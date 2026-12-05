---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/20-interfaz-pyside6.md
temas: [pyside6, qt6, qt_designer, ui, qthread, matplotlib, invariantes_cpp]
origen: AGENTS.md
---

# 20 — Interfaces Gráficas PySide6 (Qt6) y Flujo Híbrido `.ui`

## 1. Flujo Híbrido Obligatorio (`.ui` + Controlador Python)

1. Toda nueva ventana, diálogo o módulo de interfaz se diseña **primero como archivo `.ui`** válido para Qt Designer en `src/ui/disenos/` con `objectName` descriptivos en español (`btn_importar_ipu`, `arbol_presupuesto`, `tabla_apu`).
2. Se carga vía `QUiLoader` o módulo generado con `pyside6-uic`, manteniendo la lógica completamente separada en `src/ui/modulos/`.
3. Nunca renombrar `objectName` existentes sin actualizar sus referencias y notificar al usuario.

## 2. Arquitectura de Módulos y UX de Ingeniería

* Cada módulo principal (Base de Precios/APU, Presupuesto, Cronograma, Fórmula Polinómica/Planillas) se implementa como un **`QWidget` puro** con señal `cerrado = Signal()` para integrarse en pestañas o docks de `src/aplicacion.py`.
* Usar `QFormLayout`, `QGridLayout` y `QSplitter` para que las ventanas sean redimensionables y limpias.
* Preferir `QTreeView` y `QTableView` con modelos personalizados (`QAbstractItemModel` / `QAbstractTableModel`) sobre `QTableWidget` cuando se manejan cientos o miles de rubros/recursos.
* Incluir **tooltips descriptivos** con unidades de ingeniería (`USD`, `USD/h`, `m³`, `m²`, `kg`, `h`, `%`).

## 3. Invariantes Críticos Qt6 / C++ y Hilos

* **Nunca usar `delattr`** sobre atributos que referencian widgets Qt; usar `deleteLater()`.
* **Nunca llamar a `plt.close()`** sobre figuras embebidas en `FigureCanvasQTAgg` (usar `fig.clear()` + `canvas.draw_idle()`).
* **Toda operación pesada** (importación `.ipu`/`.ipe`/`.pro`, recálculo masivo de bases, generación de PDF/Excel) se ejecuta en **`QThread`** con señales de progreso (`progreso = Signal(int, str)`), manteniendo la UI 100 % responsiva.
