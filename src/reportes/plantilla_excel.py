"""Plantilla institucional para los reportes Excel de SISPRU.

Dos piezas independientes del contenido:

- **Tema**: colores, fuente y formatos numéricos, en
  ``recursos/plantillas/estilos_excel.json``. Sin archivo se usan los valores
  actuales, de modo que la salida no cambia.
- **Membrete de impresión**: encabezado y pie de página del libro (entidad, RUC,
  pie y numeración), que Excel muestra al imprimir. No inserta filas ni mueve
  celdas, así que no puede romper la maquetación existente.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from src.reportes.membrete import Membrete, cargar_membrete

RAIZ = Path(__file__).resolve().parents[2]
RUTA_ESTILOS = RAIZ / "recursos" / "plantillas" / "estilos_excel.json"
RUTA_EJEMPLO = RAIZ / "recursos" / "plantillas" / "estilos_excel.ejemplo.json"


@dataclass(frozen=True)
class EstilosExcel:
    """Colores, tipografía y formatos de los libros exportados."""

    color_primario: str = "1F4E78"
    color_secundario: str = "D9E1F2"
    color_total: str = "E2EFDA"
    color_borde: str = "BFBFBF"
    fuente: str = "Calibri"
    tamano_titulo: int = 13
    formato_moneda: str = "#,##0.00"
    formato_cantidad: str = "#,##0.0000"


def cargar_estilos(ruta: Path | str | None = None) -> EstilosExcel:
    """Carga el tema desde JSON; ante cualquier problema devuelve los valores actuales."""
    destino = Path(ruta) if ruta is not None else RUTA_ESTILOS
    if not destino.exists():
        return EstilosExcel()
    try:
        datos = json.loads(destino.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return EstilosExcel()
    if not isinstance(datos, dict):
        return EstilosExcel()

    base = EstilosExcel()
    return EstilosExcel(
        color_primario=str(datos.get("color_primario", base.color_primario)),
        color_secundario=str(datos.get("color_secundario", base.color_secundario)),
        color_total=str(datos.get("color_total", base.color_total)),
        color_borde=str(datos.get("color_borde", base.color_borde)),
        fuente=str(datos.get("fuente", base.fuente)),
        tamano_titulo=int(datos.get("tamano_titulo", base.tamano_titulo)),
        formato_moneda=str(datos.get("moneda", base.formato_moneda)),
        formato_cantidad=str(datos.get("cantidad", base.formato_cantidad)),
    )


def aplicar_membrete_impresion(
    hoja,
    membrete: Membrete | None = None,
) -> None:
    """Configura el encabezado y pie de impresión del libro.

    No escribe celdas: solo afecta a lo que Excel imprime, por lo que no altera
    la disposición de la hoja.
    """
    configuracion = membrete if membrete is not None else cargar_membrete()
    if configuracion is None or not configuracion.activo:
        return

    referencia = " · ".join(
        parte
        for parte in (
            configuracion.entidad,
            f"RUC {configuracion.ruc}" if configuracion.ruc else "",
            configuracion.direccion,
        )
        if parte
    )
    hoja.oddHeader.center.text = referencia
    hoja.oddHeader.center.size = 9
    hoja.oddHeader.center.font = "Calibri,Bold"
    hoja.oddHeader.right.text = "SISPRU"
    hoja.oddHeader.right.size = 9

    hoja.oddFooter.left.text = configuracion.pie or "Documento generado por SISPRU"
    hoja.oddFooter.left.size = 8
    hoja.oddFooter.right.text = "Página &P de &N"
    hoja.oddFooter.right.size = 8
