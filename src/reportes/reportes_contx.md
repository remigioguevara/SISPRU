---
proyecto: SISPRU
tipo: contexto_tecnico
archivo: src/reportes/
temas: [reportlab, pdf, openpyxl, excel, curva_s, reportes]
generado: 2026-12-04
---
# `src/reportes/` — Contexto Técnico de Reportes PDF y Excel

> Generadores de reportes de ingeniería en PDF (`ReportLab`) y libros Excel formateados (`openpyxl`) para APU, Presupuesto, Cronograma Valorado (Curva S) y Fórmula Polinómica.

**Ruta**: `src/reportes/`  
**Dependencias**: `openpyxl 3.1.5`, `reportlab 5.1.3`, `matplotlib` (API orientada a objetos `Figure` sin `pyplot`), `src/nucleo/`

## Funciones Clave
- `exportador_excel.py`: `exportar_apu_excel`, `exportar_presupuesto_excel`, `exportar_cronograma_excel`, `exportar_reajuste_excel`.
- `generador_pdf.py`: `generar_pdf_apu`, `generar_pdf_presupuesto`, `generar_pdf_cronograma` (incrusta Curva S desde `BytesIO`).

## Checklist de Regresión
- [ ] `pytest pruebas/test_reportes.py pruebas/test_fase11c_ui_y_reportes_normativos.py` valida generación y lectura real de `.xlsx` y `.pdf` con encabezados normativos SISPRU (CPC y Fecha Base $B_0$).
- [ ] Cero llamadas a `plt.close()` o `matplotlib.pyplot` en `generador_pdf.py`.

## Actualización 2026-12-05

- `membrete.py`: hoja membretada opcional desde `recursos/plantillas/membrete.json`
  (entidad, RUC, logo, pie y firmas). Sin archivo, la salida no cambia.
- `plantilla_excel.py`: tema desde `estilos_excel.json` y membrete **de impresión**
  (encabezado y pie del libro), que no altera filas ni celdas.
- Los PDF ya no recortan descripciones: usan `Paragraph` con escapado y numeración
  de página. El bloque de firmas se imprime en el presupuesto.
- Los Excel guardan `Decimal` sin `float()`; verificado en el XML interno.
- La jerarquía de capítulos se recorre con `src/nucleo/jerarquia.py`, compartida
  por PDF y Excel.
