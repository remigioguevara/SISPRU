"""Generadores de reportes técnicos en PDF mediante ReportLab para SISPRU."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path
from xml.sax.saxutils import escape

from matplotlib.figure import Figure
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from src.nucleo.apu import ResultadoApu
from src.nucleo.cronograma import ResultadoCronograma
from src.nucleo.disciplinas import norma_de_disciplina
from src.nucleo.etiquetas import etiqueta_grupo
from src.nucleo.jerarquia import recorrer_capitulos
from src.nucleo.presupuesto import CapituloCalculado, ResultadoPresupuesto
from src.reportes.membrete import (
    Membrete,
    bloque_firmas,
    cargar_membrete,
    dibujar_membrete,
)

_COLOR_AZUL = colors.HexColor("#1F4E78")
_COLOR_CAPITULO = colors.HexColor("#D9E1F2")
_COLOR_TOTAL = colors.HexColor("#E2EFDA")
_COLOR_GRIS = colors.HexColor("#BFBFBF")

_ESTILO_CELDA = ParagraphStyle("CeldaSispru", fontName="Helvetica", fontSize=8, leading=9.5)


def _celda(texto: str, nivel: int = 0) -> Paragraph:
    """Devuelve el texto como celda con ajuste de línea y sangría por nivel.

    Sustituye el recorte con ``[:N]`` que perdía descripciones en silencio. El
    texto se escapa porque puede contener ``&`` o ``<``.
    """
    sangria = "&nbsp;" * (nivel * 4)
    return Paragraph(f"{sangria}{escape(texto)}", _ESTILO_CELDA)


def _numerar_pagina(lienzo, documento) -> None:
    """Escribe el número de página al pie de cada hoja."""
    lienzo.saveState()
    lienzo.setFont("Helvetica", 7.5)
    lienzo.setFillColor(colors.HexColor("#666666"))
    lienzo.drawRightString(
        A4[0] - 1.5 * cm,
        0.9 * cm,
        f"SISPRU · Página {documento.page}",
    )
    lienzo.restoreState()


def _crear_documento(destino: Path, config: Membrete | None) -> SimpleDocTemplate:
    """Crea el documento con márgenes ampliados cuando hay hoja membretada."""
    activo = config is not None and config.activo
    return SimpleDocTemplate(
        str(destino),
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=(3.6 * cm) if activo else (1.5 * cm),
        bottomMargin=(2.2 * cm) if activo else (1.5 * cm),
    )


def _pagina(config: Membrete | None):
    """Devuelve el callback de página: membrete si lo hay, numeración si no."""
    if config is None or not config.activo:
        return _numerar_pagina
    return lambda lienzo, documento: dibujar_membrete(lienzo, documento, config)


def _construir(
    doc: SimpleDocTemplate,
    elementos: list,
    config: Membrete | None,
    con_firmas: bool = False,
) -> None:
    """Construye el PDF añadiendo el bloque de firmas cuando corresponde."""
    if con_firmas and config is not None and config.firmas:
        elementos = [*elementos, *bloque_firmas(config)]
    doc.build(
        elementos,
        onFirstPage=_pagina(config),
        onLaterPages=_pagina(config),
    )


def _estilos_base():
    hoja = getSampleStyleSheet()
    titulo = ParagraphStyle(
        "TituloSispru",
        parent=hoja["Heading1"],
        fontSize=13,
        textColor=_COLOR_AZUL,
        spaceAfter=6,
    )
    subtitulo = ParagraphStyle(
        "SubtituloSispru",
        parent=hoja["Normal"],
        fontSize=9.5,
        textColor=colors.HexColor("#333333"),
        spaceAfter=10,
    )
    return titulo, subtitulo


def generar_pdf_apu(
    resultado: ResultadoApu,
    ruta_salida: Path | str,
    membrete: Membrete | None = None,
) -> Path:
    """Genera el reporte PDF profesional de un Análisis de Precio Unitario."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    config = membrete if membrete is not None else cargar_membrete()
    doc = _crear_documento(destino, config)
    titulo_st, sub_st = _estilos_base()
    elementos = [
        Paragraph("SISPRU — ANÁLISIS DE PRECIO UNITARIO (APU)", titulo_st),
        Paragraph(
            f"<b>Código:</b> {resultado.codigo} &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"<b>Unidad:</b> {resultado.unidad}<br/>"
            f"<b>Rubro:</b> {resultado.descripcion}",
            sub_st,
        ),
    ]

    filas = [["Grupo", "Código", "Descripción", "Und.", "Cant.", "Rend.", "Tarifa", "Parcial"]]
    for lin in resultado.lineas:
        filas.append(
            [
                etiqueta_grupo(lin.grupo),
                lin.codigo_recurso,
                _celda(lin.descripcion),
                lin.unidad,
                f"{lin.cantidad:.4f}",
                f"{lin.rendimiento:.4f}",
                f"{lin.tarifa:.4f}",
                f"{lin.costo_parcial:.4f}",
            ]
        )

    tabla = Table(
        filas,
        colWidths=[1.3 * cm, 2.0 * cm, 6.2 * cm, 1.3 * cm, 1.7 * cm, 1.7 * cm, 1.8 * cm, 2.0 * cm],
    )
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _COLOR_AZUL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (4, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, _COLOR_GRIS),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F7F9FC")]),
            ]
        )
    )
    elementos.append(tabla)
    elementos.append(Spacer(1, 0.5 * cm))

    resumen = [
        ["Subtotal Equipos (USD)", f"{resultado.subtotal_equipo:.4f}"],
        ["Subtotal Mano de Obra (USD)", f"{resultado.subtotal_mano_obra:.4f}"],
        ["Subtotal Materiales (USD)", f"{resultado.subtotal_materiales:.4f}"],
        ["Subtotal Transporte (USD)", f"{resultado.subtotal_transporte:.4f}"],
        ["COSTO DIRECTO (USD)", f"{resultado.costo_directo:.4f}"],
        [f"Costos Indirectos ({resultado.porcentaje_indirectos:.2f}%)", f"{resultado.costo_indirecto:.4f}"],
        ["PRECIO UNITARIO TOTAL (USD)", f"{resultado.precio_unitario:.2f}"],
    ]
    tabla_res = Table(resumen, colWidths=[12.0 * cm, 6.0 * cm])
    tabla_res.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 4), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), _COLOR_TOTAL),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, _COLOR_GRIS),
            ]
        )
    )
    elementos.append(tabla_res)

    _construir(doc, elementos, config)
    return destino


def _aplanar_capitulos_pdf(
    capitulos: Iterable[CapituloCalculado],
    filas: list[list[object]],
    indices_cap: list[int],
    nivel: int = 0,
) -> None:
    """Aplana la jerarquía para la tabla del PDF usando el recorrido único."""
    for nivel_actual, cap in recorrer_capitulos(capitulos, nivel):
        indices_cap.append(len(filas))
        filas.append(
            [
                cap.codigo,
                _celda(cap.descripcion, nivel_actual),
                "",
                "",
                f"{cap.total_directo:.2f}",
                "",
                f"{cap.total_presupuesto:.2f}",
            ]
        )
        for item in cap.items:
            filas.append(
                [
                    item.codigo,
                    _celda(item.descripcion, nivel_actual + 1),
                    item.unidad,
                    f"{item.cantidad:.2f}",
                    f"{item.costo_directo_unitario:.2f}",
                    f"{item.precio_unitario:.2f}",
                    f"{item.subtotal_total:.2f}",
                ]
            )


def generar_pdf_presupuesto(
    resultado: ResultadoPresupuesto,
    nombre_proyecto: str,
    ruta_salida: Path | str,
    codigo_cpc: str = "",
    fecha_base_b0: str = "",
    disciplina: str = "",
    membrete: Membrete | None = None,
) -> Path:
    """Genera el reporte PDF de la Tabla de Descripción de Rubros y Presupuesto de Obra."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    config = membrete if membrete is not None else cargar_membrete()
    doc = _crear_documento(destino, config)
    titulo_st, sub_st = _estilos_base()
    meta_extra = ""
    if codigo_cpc:
        meta_extra += f" &nbsp;&nbsp;|&nbsp;&nbsp; <b>CPC:</b> {codigo_cpc}"
    if fecha_base_b0:
        meta_extra += f" &nbsp;&nbsp;|&nbsp;&nbsp; <b>Fecha Base B0:</b> {fecha_base_b0}"
    if disciplina:
        norma = norma_de_disciplina(disciplina)
        etiqueta = f"{disciplina} · {norma}" if norma else disciplina
        meta_extra += f" &nbsp;&nbsp;|&nbsp;&nbsp; <b>Disciplina:</b> {etiqueta}"
    elementos = [
        Paragraph("SISPRU — TABLA DE DESCRIPCIÓN DE RUBROS Y PRESUPUESTO DE OBRA", titulo_st),
        Paragraph(f"<b>Obra / Proceso:</b> {nombre_proyecto}{meta_extra}", sub_st),
    ]

    filas = [["Código", "Descripción", "Und.", "Cant.", "C. Directo", "P. Unit.", "Subtotal"]]
    indices_cap: list[int] = []
    _aplanar_capitulos_pdf(resultado.capitulos, filas, indices_cap)

    estilos = [
        ("BACKGROUND", (0, 0), (-1, 0), _COLOR_AZUL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
        ("GRID", (0, 0), (-1, -1), 0.4, _COLOR_GRIS),
    ]
    for idx in indices_cap:
        estilos.append(("BACKGROUND", (0, idx), (-1, idx), _COLOR_CAPITULO))
        estilos.append(("FONTNAME", (0, idx), (-1, idx), "Helvetica-Bold"))

    tabla = Table(
        filas,
        colWidths=[2.0 * cm, 6.8 * cm, 1.3 * cm, 1.8 * cm, 2.0 * cm, 1.9 * cm, 2.2 * cm],
    )
    tabla.setStyle(TableStyle(estilos))
    elementos.append(tabla)
    elementos.append(Spacer(1, 0.5 * cm))

    totales = [
        ["Costo Directo Total (USD)", f"{resultado.total_directo:.2f}"],
        [f"Costos Indirectos ({resultado.porcentaje_indirectos:.2f}%)", f"{resultado.total_indirectos:.2f}"],
        ["SUBTOTAL DE OBRA (USD)", f"{resultado.subtotal_obra:.2f}"],
        [f"IVA ({resultado.porcentaje_iva:.2f}%)", f"{resultado.valor_iva:.2f}"],
        ["TOTAL GENERAL (USD)", f"{resultado.total_general:.2f}"],
    ]
    t_tot = Table(totales, colWidths=[12.0 * cm, 6.0 * cm])
    t_tot.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 2), (-1, -1), "Helvetica-Bold"),
                ("BACKGROUND", (0, -1), (-1, -1), _COLOR_TOTAL),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, _COLOR_GRIS),
            ]
        )
    )
    elementos.append(t_tot)

    _construir(doc, elementos, config, con_firmas=True)
    return destino


def generar_pdf_cronograma(
    resultado: ResultadoCronograma,
    nombre_proyecto: str,
    ruta_salida: Path | str,
    membrete: Membrete | None = None,
) -> Path:
    """Genera el reporte PDF del Cronograma Valorado con gráfico Curva S incrustado."""
    destino = Path(ruta_salida)
    destino.parent.mkdir(parents=True, exist_ok=True)

    config = membrete if membrete is not None else cargar_membrete()
    doc = _crear_documento(destino, config)
    titulo_st, sub_st = _estilos_base()
    elementos = [
        Paragraph("SISPRU — CRONOGRAMA VALORADO Y CURVA S", titulo_st),
        Paragraph(
            f"<b>Proyecto:</b> {nombre_proyecto} &nbsp;|&nbsp; "
            f"<b>Duración:</b> {resultado.duracion_total_laborable} días hábiles &nbsp;|&nbsp; "
            f"<b>Total:</b> {resultado.monto_total_programado:.2f} USD",
            sub_st,
        ),
    ]

    filas = [["Período", "Inicio", "Fin", "Parcial (USD)", "% Parcial", "Acumulado (USD)", "% Acum."]]
    for per in resultado.periodos:
        filas.append(
            [
                per.etiqueta,
                per.fecha_inicio.isoformat(),
                per.fecha_fin.isoformat(),
                f"{per.monto_parcial:.2f}",
                f"{per.porcentaje_parcial:.2f}%",
                f"{per.monto_acumulado:.2f}",
                f"{per.porcentaje_acumulado:.2f}%",
            ]
        )

    tabla = Table(filas, colWidths=[2.3 * cm, 2.4 * cm, 2.4 * cm, 3.0 * cm, 2.2 * cm, 3.3 * cm, 2.4 * cm])
    tabla.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), _COLOR_AZUL),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("ALIGN", (3, 1), (-1, -1), "RIGHT"),
                ("GRID", (0, 0), (-1, -1), 0.4, _COLOR_GRIS),
            ]
        )
    )
    elementos.append(tabla)
    elementos.append(Spacer(1, 0.6 * cm))

    if resultado.periodos:
        fig = Figure(figsize=(6.8, 3.2), dpi=150)
        eje = fig.add_subplot(111)
        etiquetas = [p.etiqueta for p in resultado.periodos]
        parciales = [float(p.monto_parcial) for p in resultado.periodos]
        acum_pct = [float(p.porcentaje_acumulado) for p in resultado.periodos]
        eje.bar(etiquetas, parciales, alpha=0.45, color="#4e79a7")
        eje.set_ylabel("Parcial (USD)", color="#4e79a7", fontsize=8)
        eje.tick_params(axis="x", rotation=30, labelsize=7)
        eje2 = eje.twinx()
        eje2.plot(etiquetas, acum_pct, marker="o", linewidth=1.8, color="#e15759")
        eje2.set_ylabel("Avance Acumulado (%)", color="#e15759", fontsize=8)
        eje2.set_ylim(0, 108)
        eje.grid(True, linestyle="--", alpha=0.35)
        eje.set_title("Curva S — Avance Valorado", fontsize=9)
        fig.tight_layout()

        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=150)
        buffer.seek(0)
        elementos.append(Image(buffer, width=16.5 * cm, height=7.8 * cm))

    _construir(doc, elementos, config)
    return destino
