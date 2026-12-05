"""Hoja membretada configurable para los reportes PDF de SISPRU.

La configuración vive en ``recursos/plantillas/membrete.json``. Si el archivo no
existe (o está vacío), los generadores se comportan exactamente como antes: esta
capa es **aditiva** y nunca impone una identidad institucional por defecto.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, Spacer, Table, TableStyle

RAIZ = Path(__file__).resolve().parents[2]
RUTA_MEMBRETE = RAIZ / "recursos" / "plantillas" / "membrete.json"
RUTA_EJEMPLO = RAIZ / "recursos" / "plantillas" / "membrete.ejemplo.json"

_AZUL = colors.HexColor("#1F4E78")
_GRIS = colors.HexColor("#666666")


@dataclass(frozen=True)
class Firma:
    """Una línea de firma del reporte."""

    rol: str
    nombre: str = ""
    cargo: str = ""


@dataclass(frozen=True)
class Membrete:
    """Datos institucionales que se dibujan en cada página."""

    entidad: str = ""
    ruc: str = ""
    direccion: str = ""
    telefono: str = ""
    email: str = ""
    pie: str = ""
    logo: Path | None = None
    firmas: tuple[Firma, ...] = field(default_factory=tuple)

    @property
    def activo(self) -> bool:
        """Indica si hay algo que dibujar; sin datos se conserva la salida original."""
        return bool(self.entidad or self.logo is not None)


def _leer_firmas(datos: object) -> tuple[Firma, ...]:
    if not isinstance(datos, list):
        return ()
    firmas: list[Firma] = []
    for elemento in datos:
        if not isinstance(elemento, dict):
            continue
        firmas.append(
            Firma(
                rol=str(elemento.get("rol", "")).strip(),
                nombre=str(elemento.get("nombre", "")).strip(),
                cargo=str(elemento.get("cargo", "")).strip(),
            )
        )
    return tuple(firmas)


def cargar_membrete(ruta: Path | str | None = None) -> Membrete | None:
    """Carga la hoja membretada.

    Args:
        ruta: archivo JSON; por omisión ``recursos/plantillas/membrete.json``.

    Returns:
        La configuración, o ``None`` si el archivo no existe, no es JSON válido o
        no contiene entidad ni logo.
    """
    destino = Path(ruta) if ruta is not None else RUTA_MEMBRETE
    if not destino.exists():
        return None
    try:
        datos = json.loads(destino.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return None
    if not isinstance(datos, dict):
        return None

    logo_texto = str(datos.get("logo", "")).strip()
    logo = (RAIZ / logo_texto) if logo_texto else None
    if logo is not None and not logo.exists():
        logo = None

    configuracion = Membrete(
        entidad=str(datos.get("entidad", "")).strip(),
        ruc=str(datos.get("ruc", "")).strip(),
        direccion=str(datos.get("direccion", "")).strip(),
        telefono=str(datos.get("telefono", "")).strip(),
        email=str(datos.get("email", "")).strip(),
        pie=str(datos.get("pie", "")).strip(),
        logo=logo,
        firmas=_leer_firmas(datos.get("firmas")),
    )
    return configuracion if configuracion.activo else None


def _lineas_institucionales(membrete: Membrete) -> list[str]:
    lineas = [membrete.entidad] if membrete.entidad else []
    detalle = " · ".join(
        parte
        for parte in (
            f"RUC {membrete.ruc}" if membrete.ruc else "",
            membrete.direccion,
            membrete.telefono,
            membrete.email,
        )
        if parte
    )
    if detalle:
        lineas.append(detalle)
    return lineas


def dibujar_membrete(lienzo, documento, membrete: Membrete) -> None:
    """Dibuja la banda institucional superior y el pie con numeración."""
    ancho, alto = A4
    margen = 1.5 * cm
    y = alto - 1.2 * cm

    if membrete.logo is not None:
        try:
            lienzo.drawImage(
                str(membrete.logo),
                margen,
                y - 1.1 * cm,
                width=1.4 * cm,
                height=1.4 * cm,
                mask="auto",
                preserveAspectRatio=True,
                anchor="sw",
            )
        except Exception:  # pragma: no cover - imagen corrupta o formato no soportado
            pass

    lienzo.saveState()
    lienzo.setFillColor(_AZUL)
    lienzo.setFont("Helvetica-Bold", 11)
    texto_x = margen + (1.7 * cm if membrete.logo is not None else 0)
    lineas = _lineas_institucionales(membrete)
    if lineas:
        lienzo.drawString(texto_x, y, lineas[0])
    if len(lineas) > 1:
        lienzo.setFillColor(colors.HexColor("#333333"))
        lienzo.setFont("Helvetica", 7.5)
        lienzo.drawString(texto_x, y - 0.45 * cm, lineas[1])

    lienzo.setStrokeColor(_AZUL)
    lienzo.setLineWidth(0.8)
    lienzo.line(margen, y - 0.85 * cm, ancho - margen, y - 0.85 * cm)

    lienzo.setFillColor(_GRIS)
    lienzo.setFont("Helvetica", 7.5)
    pie = membrete.pie or "Documento generado por SISPRU"
    lienzo.drawString(margen, 0.9 * cm, pie)
    lienzo.drawRightString(ancho - margen, 0.9 * cm, f"SISPRU · Página {documento.page}")
    lienzo.restoreState()


def bloque_firmas(membrete: Membrete) -> list[object]:
    """Devuelve el bloque de firmas configurado, listo para añadir al flujo."""
    if not membrete.firmas:
        return []

    estilo_rol = ParagraphStyle(
        "FirmaRol", fontName="Helvetica-Bold", fontSize=8, leading=10, alignment=1
    )
    estilo_detalle = ParagraphStyle(
        "FirmaDetalle", fontName="Helvetica", fontSize=8, leading=10, alignment=1
    )

    columnas: list[list[object]] = []
    for firma in membrete.firmas:
        celda = [
            Spacer(1, 1.6 * cm),
            Paragraph(firma.rol, estilo_rol),
            Paragraph(firma.nombre or " ", estilo_detalle),
            Paragraph(firma.cargo or " ", estilo_detalle),
        ]
        columnas.append(celda)

    tabla = Table([columnas], colWidths=[18.0 * cm / len(columnas)] * len(columnas))
    estilos: list[tuple] = [
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
    ]
    for indice in range(len(columnas)):
        estilos.append(
            ("LINEABOVE", (indice, 0), (indice, 0), 0.6, colors.HexColor("#333333"))
        )
    tabla.setStyle(TableStyle(estilos))
    return [Spacer(1, 0.8 * cm), tabla]
