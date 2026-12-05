"""Motor de cálculo puro para Presupuestos Jerárquicos y Desglose de Recursos."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from typing import Iterable

from src.nucleo.apu import (
    CERO,
    CIEN,
    GrupoComponente,
    ResultadoApu,
    calcular_precio_unitario,
    redondear,
)


@dataclass(frozen=True)
class ItemPresupuestoEntrada:
    """Rubro presupuestado dentro de un capítulo."""

    codigo: str
    item: str
    descripcion: str
    unidad: str
    cantidad: Decimal
    costo_directo_unitario: Decimal
    apu: ResultadoApu | None = None


@dataclass(frozen=True)
class CapituloEntrada:
    """Nodo jerárquico de capítulo o subcapítulo del presupuesto."""

    codigo: str
    descripcion: str
    items: list[ItemPresupuestoEntrada] = field(default_factory=list)
    subcapitulos: list[CapituloEntrada] = field(default_factory=list)


@dataclass(frozen=True)
class ItemPresupuestoCalculado:
    """Rubro con precio unitario (con indirectos) y totales calculados."""

    codigo: str
    item: str
    descripcion: str
    unidad: str
    cantidad: Decimal
    costo_directo_unitario: Decimal
    precio_unitario: Decimal
    subtotal_directo: Decimal
    subtotal_total: Decimal


@dataclass(frozen=True)
class CapituloCalculado:
    """Capítulo o subcapítulo con totales agregados recursivamente."""

    codigo: str
    descripcion: str
    items: list[ItemPresupuestoCalculado] = field(default_factory=list)
    subcapitulos: list[CapituloCalculado] = field(default_factory=list)
    total_directo: Decimal = CERO
    total_presupuesto: Decimal = CERO


@dataclass(frozen=True)
class ResultadoPresupuesto:
    """Resultado integral del presupuesto de un proyecto."""

    capitulos: list[CapituloCalculado]
    porcentaje_indirectos: Decimal
    porcentaje_iva: Decimal
    total_directo: Decimal
    total_indirectos: Decimal
    subtotal_obra: Decimal
    valor_iva: Decimal
    total_general: Decimal


@dataclass(frozen=True)
class RecursoConsolidado:
    """Recurso explotado y totalizado para toda la obra."""

    codigo_recurso: str
    descripcion: str
    unidad: str
    grupo: GrupoComponente
    cantidad_total: Decimal
    tarifa_promedio: Decimal
    costo_total: Decimal
    incidencia_porcentual: Decimal


def _calcular_capitulo_recursivo(
    capitulo: CapituloEntrada,
    porcentaje_indirectos: Decimal,
    decimales_precio: int,
    decimales_total: int,
) -> CapituloCalculado:
    items_calc: list[ItemPresupuestoCalculado] = []
    acum_directo = CERO
    acum_total = CERO

    for item in capitulo.items:
        if item.cantidad < CERO or item.costo_directo_unitario < CERO:
            raise ValueError(
                f"Cantidad y costo directo del rubro '{item.codigo}' deben ser >= 0."
            )
        _, precio_u = calcular_precio_unitario(
            item.costo_directo_unitario, porcentaje_indirectos, decimales_precio
        )
        sub_directo = redondear(
            item.cantidad * item.costo_directo_unitario, decimales_total
        )
        sub_total = redondear(item.cantidad * precio_u, decimales_total)
        acum_directo += sub_directo
        acum_total += sub_total
        items_calc.append(
            ItemPresupuestoCalculado(
                codigo=item.codigo,
                item=item.item,
                descripcion=item.descripcion,
                unidad=item.unidad,
                cantidad=item.cantidad,
                costo_directo_unitario=item.costo_directo_unitario,
                precio_unitario=precio_u,
                subtotal_directo=sub_directo,
                subtotal_total=sub_total,
            )
        )

    subcaps_calc: list[CapituloCalculado] = []
    for sub in capitulo.subcapitulos:
        sub_calc = _calcular_capitulo_recursivo(
            sub, porcentaje_indirectos, decimales_precio, decimales_total
        )
        acum_directo += sub_calc.total_directo
        acum_total += sub_calc.total_presupuesto
        subcaps_calc.append(sub_calc)

    return CapituloCalculado(
        codigo=capitulo.codigo,
        descripcion=capitulo.descripcion,
        items=items_calc,
        subcapitulos=subcaps_calc,
        total_directo=redondear(acum_directo, decimales_total),
        total_presupuesto=redondear(acum_total, decimales_total),
    )


def calcular_presupuesto(
    capitulos: Iterable[CapituloEntrada],
    porcentaje_indirectos: Decimal = CERO,
    porcentaje_iva: Decimal = CERO,
    decimales_precio: int = 2,
    decimales_total: int = 2,
) -> ResultadoPresupuesto:
    """Calcula un presupuesto jerárquico completo con indirectos e IVA opcional."""
    if porcentaje_indirectos < CERO or porcentaje_iva < CERO:
        raise ValueError("Los porcentajes de indirectos e IVA no pueden ser negativos.")

    caps_calc = [
        _calcular_capitulo_recursivo(
            cap, porcentaje_indirectos, decimales_precio, decimales_total
        )
        for cap in capitulos
    ]

    total_directo = redondear(sum((c.total_directo for c in caps_calc), CERO), decimales_total)
    subtotal_obra = redondear(
        sum((c.total_presupuesto for c in caps_calc), CERO), decimales_total
    )
    total_indirectos = redondear(subtotal_obra - total_directo, decimales_total)
    valor_iva = redondear(subtotal_obra * (porcentaje_iva / CIEN), decimales_total)
    total_general = redondear(subtotal_obra + valor_iva, decimales_total)

    return ResultadoPresupuesto(
        capitulos=caps_calc,
        porcentaje_indirectos=porcentaje_indirectos,
        porcentaje_iva=porcentaje_iva,
        total_directo=total_directo,
        total_indirectos=total_indirectos,
        subtotal_obra=subtotal_obra,
        valor_iva=valor_iva,
        total_general=total_general,
    )


def _recolectar_items(capitulos: Iterable[CapituloEntrada]) -> list[ItemPresupuestoEntrada]:
    recolectados: list[ItemPresupuestoEntrada] = []
    for cap in capitulos:
        recolectados.extend(cap.items)
        recolectados.extend(_recolectar_items(cap.subcapitulos))
    return recolectados


def calcular_desglose_recursos(
    capitulos: Iterable[CapituloEntrada],
    decimales_cantidad: int = 4,
    decimales_costo: int = 2,
) -> list[RecursoConsolidado]:
    """Explota todos los APU del presupuesto para consolidar cantidades y costos por recurso."""
    acumulado: dict[tuple[GrupoComponente, str], dict[str, object]] = {}

    for item in _recolectar_items(capitulos):
        if item.apu is None or item.cantidad == CERO:
            continue
        for linea in item.apu.lineas:
            clave = (linea.grupo, linea.codigo_recurso)
            cant_obra = item.cantidad * linea.cantidad_efectiva
            costo_obra = item.cantidad * linea.costo_parcial
            if clave not in acumulado:
                acumulado[clave] = {
                    "descripcion": linea.descripcion,
                    "unidad": linea.unidad,
                    "cantidad": CERO,
                    "costo": CERO,
                }
            acumulado[clave]["cantidad"] = acumulado[clave]["cantidad"] + cant_obra  # type: ignore[operator]
            acumulado[clave]["costo"] = acumulado[clave]["costo"] + costo_obra  # type: ignore[operator]

    costo_total_global = sum((v["costo"] for v in acumulado.values()), CERO)  # type: ignore[arg-type]

    resultado: list[RecursoConsolidado] = []
    for (grupo, codigo), datos in acumulado.items():
        cantidad_total: Decimal = datos["cantidad"]  # type: ignore[assignment]
        costo_total: Decimal = datos["costo"]  # type: ignore[assignment]
        tarifa_prom = (
            redondear(costo_total / cantidad_total, 4) if cantidad_total > CERO else CERO
        )
        incidencia = (
            redondear((costo_total / costo_total_global) * CIEN, 4)
            if costo_total_global > CERO
            else CERO
        )
        resultado.append(
            RecursoConsolidado(
                codigo_recurso=codigo,
                descripcion=str(datos["descripcion"]),
                unidad=str(datos["unidad"]),
                grupo=grupo,
                cantidad_total=redondear(cantidad_total, decimales_cantidad),
                tarifa_promedio=tarifa_prom,
                costo_total=redondear(costo_total, decimales_costo),
                incidencia_porcentual=incidencia,
            )
        )

    resultado.sort(key=lambda r: (-r.costo_total, r.grupo, r.codigo_recurso))
    return resultado
