"""Exportadores profesionales a Excel (.xlsx) mediante openpyxl para SISPRU."""

from __future__ import annotations

from pathlib import Path
from typing import Iterable

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from src.nucleo.apu import ResultadoApu
from src.nucleo.cronograma import ResultadoCronograma
from src.nucleo.etiquetas import etiqueta_grupo
from src.nucleo.jerarquia import recorrer_capitulos
from src.nucleo.presupuesto import (
    CapituloCalculado,
    RecursoConsolidado,
    ResultadoPresupuesto,
)
from src.nucleo.reajuste import ResultadoFormulaPolinomica, ResultadoReajuste
from src.reportes.plantilla_excel import aplicar_membrete_impresion, cargar_estilos

_TEMA = cargar_estilos()
_RELLENO_ENCABEZADO = PatternFill("solid", fgColor=_TEMA.color_primario)
_RELLENO_CAPITULO = PatternFill("solid", fgColor=_TEMA.color_secundario)
_RELLENO_TOTAL = PatternFill("solid", fgColor=_TEMA.color_total)
_FUENTE_ENCABEZADO = Font(name=_TEMA.fuente, size=10, bold=True, color="FFFFFF")
_FUENTE_TITULO = Font(
    name=_TEMA.fuente, size=_TEMA.tamano_titulo, bold=True, color=_TEMA.color_primario
)
_FUENTE_NEGRITA = Font(name=_TEMA.fuente, size=10, bold=True)
_BORDE_FINO = Border(
    left=Side(style="thin", color=_TEMA.color_borde),
    right=Side(style="thin", color=_TEMA.color_borde),
    top=Side(style="thin", color=_TEMA.color_borde),
    bottom=Side(style="thin", color=_TEMA.color_borde),
)


def _estilizar_encabezados(hoja, fila: int, columnas: int) -> None:
    for col in range(1, columnas + 1):
        celda = hoja.cell(row=fila, column=col)
        celda.fill = _RELLENO_ENCABEZADO
        celda.font = _FUENTE_ENCABEZADO
        celda.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        celda.border = _BORDE_FINO


def _autoajustar_columnas(hoja, anchos_min: dict[int, int] | None = None) -> None:
    anchos_min = anchos_min or {}
    for col_idx, col_celdas in enumerate(hoja.columns, start=1):
        max_len = max(
            (len(str(c.value)) if c.value is not None else 0 for c in col_celdas),
            default=10,
        )
        ancho = max(min(max_len + 4, 48), anchos_min.get(col_idx, 12))
        hoja.column_dimensions[get_column_letter(col_idx)].width = ancho


def _guardar_libro(wb, destino: Path) -> None:
    """Aplica el membrete de impresión a cada hoja y guarda el libro."""
    for hoja in wb.worksheets:
        aplicar_membrete_impresion(hoja)
    wb.save(destino)


def exportar_apu_excel(resultado: ResultadoApu, ruta_salida: Path | str) -> Path:
    """Genera una hoja Excel formateada con el Análisis de Precio Unitario."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "APU"

    ws["A1"] = "SISPRU — ANÁLISIS DE PRECIO UNITARIO (APU)"
    ws["A1"].font = _FUENTE_TITULO
    ws["A2"] = f"Código: {resultado.codigo}"
    ws["C2"] = f"Unidad: {resultado.unidad}"
    ws["A3"] = f"Rubro: {resultado.descripcion}"
    ws["A3"].font = _FUENTE_NEGRITA

    encabezados = [
        "Grupo",
        "Código",
        "Descripción",
        "Unidad",
        "Cantidad",
        "Rendimiento",
        "Modo",
        "Tarifa (USD)",
        "Costo Parcial (USD)",
    ]
    ws.append([])
    ws.append(encabezados)
    _estilizar_encabezados(ws, 5, len(encabezados))

    fila_actual = 6
    for linea in resultado.lineas:
        valores = [
            etiqueta_grupo(linea.grupo),
            linea.codigo_recurso,
            linea.descripcion,
            linea.unidad,
            linea.cantidad,
            linea.rendimiento,
            linea.tipo_rendimiento,
            linea.tarifa,
            linea.costo_parcial,
        ]
        ws.append(valores)
        for col in range(1, len(encabezados) + 1):
            c = ws.cell(row=fila_actual, column=col)
            c.border = _BORDE_FINO
            if col in (5, 6, 8, 9):
                c.number_format = "#,##0.0000"
        fila_actual += 1

    fila_actual += 1
    resumen = [
        ("Subtotal Equipos", resultado.subtotal_equipo, "#,##0.0000"),
        ("Subtotal Mano de Obra", resultado.subtotal_mano_obra, "#,##0.0000"),
        ("Subtotal Materiales", resultado.subtotal_materiales, "#,##0.0000"),
        ("Subtotal Transporte", resultado.subtotal_transporte, "#,##0.0000"),
        ("COSTO DIRECTO", resultado.costo_directo, "#,##0.0000"),
        (
            f"Costos Indirectos ({resultado.porcentaje_indirectos:.2f}%)",
            resultado.costo_indirecto,
            "#,##0.0000",
        ),
        ("PRECIO UNITARIO TOTAL (USD)", resultado.precio_unitario, "#,##0.00"),
    ]
    for etiqueta, monto, fmt in resumen:
        ws.cell(row=fila_actual, column=8, value=etiqueta).font = _FUENTE_NEGRITA
        c_val = ws.cell(row=fila_actual, column=9, value=monto)
        c_val.font = _FUENTE_NEGRITA
        c_val.number_format = fmt
        c_val.border = _BORDE_FINO
        if "PRECIO UNITARIO" in etiqueta:
            ws.cell(row=fila_actual, column=8).fill = _RELLENO_TOTAL
            c_val.fill = _RELLENO_TOTAL
        fila_actual += 1

    _autoajustar_columnas(ws, {3: 34, 8: 26, 9: 18})
    _guardar_libro(wb, destino)
    return destino


def _escribir_capitulos_excel(
    ws, capitulos: Iterable[CapituloCalculado], nivel: int = 0
) -> None:
    """Escribe capítulos, subcapítulos y rubros usando el recorrido único."""
    for nivel_actual, cap in recorrer_capitulos(capitulos, nivel):
        sangria = "  " * nivel_actual
        ws.append(
            [
                cap.codigo,
                f"{sangria}{cap.descripcion}",
                "",
                "",
                cap.total_directo,
                "",
                cap.total_presupuesto,
            ]
        )
        fila = ws.max_row
        for col in range(1, 8):
            c = ws.cell(row=fila, column=col)
            c.fill = _RELLENO_CAPITULO
            c.font = _FUENTE_NEGRITA
            c.border = _BORDE_FINO
            if col in (5, 7):
                c.number_format = "#,##0.00"

        for item in cap.items:
            ws.append(
                [
                    item.codigo,
                    f"{sangria}  {item.descripcion}",
                    item.unidad,
                    item.cantidad,
                    item.costo_directo_unitario,
                    item.precio_unitario,
                    item.subtotal_total,
                ]
            )
            fila_i = ws.max_row
            for col in range(1, 8):
                c = ws.cell(row=fila_i, column=col)
                c.border = _BORDE_FINO
                if col in (4, 5, 6, 7):
                    c.number_format = "#,##0.00"


def exportar_presupuesto_excel(
    resultado: ResultadoPresupuesto,
    nombre_proyecto: str,
    ruta_salida: Path | str,
    recursos_consolidados: Iterable[RecursoConsolidado] | None = None,
    codigo_cpc: str = "",
    fecha_base_b0: str = "",
) -> Path:
    """Exporta la Tabla de Rubros y Presupuesto (y opcionalmente Desglose de Insumos) a Excel."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Presupuesto"

    ws["A1"] = "SISPRU — TABLA DE DESCRIPCIÓN DE RUBROS Y PRESUPUESTO DE OBRA"
    ws["A1"].font = _FUENTE_TITULO
    detalle_obra = f"Obra / Proceso: {nombre_proyecto}"
    if codigo_cpc:
        detalle_obra += f" | CPC: {codigo_cpc}"
    if fecha_base_b0:
        detalle_obra += f" | Fecha Base B0: {fecha_base_b0}"
    ws["A2"] = detalle_obra
    ws["A2"].font = _FUENTE_NEGRITA

    encabezados = [
        "Código",
        "Descripción",
        "Unidad",
        "Cantidad",
        "Costo Directo (USD)",
        "Precio Unit. (USD)",
        "Subtotal (USD)",
    ]
    ws.append([])
    ws.append(encabezados)
    _estilizar_encabezados(ws, 4, len(encabezados))

    _escribir_capitulos_excel(ws, resultado.capitulos)

    ws.append([])
    totales = [
        ("Costo Directo Total", resultado.total_directo),
        (f"Costos Indirectos ({resultado.porcentaje_indirectos:.2f}%)", resultado.total_indirectos),
        ("SUBTOTAL DE OBRA", resultado.subtotal_obra),
        (f"IVA ({resultado.porcentaje_iva:.2f}%)", resultado.valor_iva),
        ("TOTAL GENERAL (USD)", resultado.total_general),
    ]
    for etiq, val in totales:
        fila = ws.max_row + 1
        c_et = ws.cell(row=fila, column=6, value=etiq)
        c_vl = ws.cell(row=fila, column=7, value=val)
        c_et.font = _FUENTE_NEGRITA
        c_vl.font = _FUENTE_NEGRITA
        c_vl.number_format = "#,##0.00"
        c_vl.border = _BORDE_FINO
        if "TOTAL GENERAL" in etiq:
            c_et.fill = _RELLENO_TOTAL
            c_vl.fill = _RELLENO_TOTAL

    _autoajustar_columnas(ws, {2: 40, 6: 26, 7: 18})

    if recursos_consolidados is not None:
        ws_rec = wb.create_sheet("Desglose_Recursos")
        enc_r = ["Grupo", "Código", "Descripción", "Unidad", "Cantidad Total", "Tarifa Prom.", "Costo Total (USD)", "Incidencia (%)"]
        ws_rec.append(enc_r)
        _estilizar_encabezados(ws_rec, 1, len(enc_r))
        for rec in recursos_consolidados:
            ws_rec.append(
                [
                    etiqueta_grupo(rec.grupo),
                    rec.codigo_recurso,
                    rec.descripcion,
                    rec.unidad,
                    rec.cantidad_total,
                    rec.tarifa_promedio,
                    rec.costo_total,
                    rec.incidencia_porcentual,
                ]
            )
            fila_r = ws_rec.max_row
            for col in range(1, len(enc_r) + 1):
                c = ws_rec.cell(row=fila_r, column=col)
                c.border = _BORDE_FINO
                if col in (5, 6, 8):
                    c.number_format = "#,##0.0000"
                elif col == 7:
                    c.number_format = "#,##0.00"
        _autoajustar_columnas(ws_rec, {3: 34})

    _guardar_libro(wb, destino)
    return destino


def exportar_cronograma_excel(
    resultado: ResultadoCronograma,
    nombre_proyecto: str,
    ruta_salida: Path | str,
) -> Path:
    """Exporta actividades Gantt y tabla de Cronograma Valorado (Curva S) a Excel."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws_act = wb.active
    ws_act.title = "Actividades"
    ws_act["A1"] = f"CRONOGRAMA DE OBRA — {nombre_proyecto}"
    ws_act["A1"].font = _FUENTE_TITULO

    enc_a = ["Código", "Actividad", "Inicio", "Fin", "Duración (días)", "Costo (USD)"]
    ws_act.append([])
    ws_act.append(enc_a)
    _estilizar_encabezados(ws_act, 3, len(enc_a))
    for act in resultado.actividades:
        ws_act.append(
            [
                act.codigo,
                act.descripcion,
                act.fecha_inicio.isoformat(),
                act.fecha_fin.isoformat(),
                act.duracion_dias,
                act.costo_total,
            ]
        )
        fila = ws_act.max_row
        for col in range(1, 7):
            c = ws_act.cell(row=fila, column=col)
            c.border = _BORDE_FINO
            if col == 6:
                c.number_format = "#,##0.00"
    _autoajustar_columnas(ws_act, {2: 36})

    ws_val = wb.create_sheet("Cronograma_Valorado")
    enc_v = ["Período", "Inicio", "Fin", "Parcial (USD)", "% Parcial", "Acumulado (USD)", "% Acumulado"]
    ws_val.append(enc_v)
    _estilizar_encabezados(ws_val, 1, len(enc_v))
    for per in resultado.periodos:
        ws_val.append(
            [
                per.etiqueta,
                per.fecha_inicio.isoformat(),
                per.fecha_fin.isoformat(),
                per.monto_parcial,
                per.porcentaje_parcial,
                per.monto_acumulado,
                per.porcentaje_acumulado,
            ]
        )
        fila = ws_val.max_row
        for col in range(1, 8):
            c = ws_val.cell(row=fila, column=col)
            c.border = _BORDE_FINO
            if col in (4, 6):
                c.number_format = "#,##0.00"
            elif col in (5, 7):
                c.number_format = "0.00"
    _autoajustar_columnas(ws_val)

    _guardar_libro(wb, destino)
    return destino


def exportar_reajuste_excel(
    formula: ResultadoFormulaPolinomica,
    reajuste: ResultadoReajuste,
    nombre_proyecto: str,
    ruta_salida: Path | str,
) -> Path:
    """Exporta Fórmula Polinómica y liquidación de Reajuste de Precios a Excel."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    wb = Workbook()
    ws = wb.active
    ws.title = "Formula_Polinomica"
    ws["A1"] = f"FÓRMULA POLINÓMICA Y REAJUSTE — {nombre_proyecto}"
    ws["A1"].font = _FUENTE_TITULO

    enc = ["Término", "Descripción", "Costo Directo (USD)", "Coeficiente Bi", "Aporte Fr"]
    ws.append([])
    ws.append(enc)
    _estilizar_encabezados(ws, 3, len(enc))
    for t in formula.terminos:
        aporte = reajuste.detalle_terminos.get(t.termino, 0)
        ws.append([t.termino, t.descripcion, t.costo_directo, t.coeficiente, aporte])
        fila = ws.max_row
        for col in range(1, 6):
            c = ws.cell(row=fila, column=col)
            c.border = _BORDE_FINO
            if col == 3:
                c.number_format = "#,##0.00"
            elif col == 4:
                c.number_format = "0.000"
            elif col == 5:
                c.number_format = "0.000000"

    ws.append([])
    for etiq, val, fmt in [
        ("Suma de Coeficientes", formula.suma_coeficientes, "0.000"),
        ("Factor de Reajuste Fr", reajuste.factor_reajuste, "0.000000"),
        ("Valor Base Planilla P0 (USD)", reajuste.valor_planilla_base, "#,##0.00"),
        ("Valor Reajustado Pr (USD)", reajuste.valor_reajustado, "#,##0.00"),
        ("REAJUSTE NETO R (USD)", reajuste.monto_reajuste, "#,##0.00"),
    ]:
        fila = ws.max_row + 1
        ws.cell(row=fila, column=4, value=etiq).font = _FUENTE_NEGRITA
        c_v = ws.cell(row=fila, column=5, value=val)
        c_v.font = _FUENTE_NEGRITA
        c_v.number_format = fmt
        c_v.border = _BORDE_FINO
        if "REAJUSTE NETO" in etiq:
            ws.cell(row=fila, column=4).fill = _RELLENO_TOTAL
            c_v.fill = _RELLENO_TOTAL

    _autoajustar_columnas(ws, {2: 36, 4: 26, 5: 18})
    _guardar_libro(wb, destino)
    return destino
