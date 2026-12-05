"""Motor de cálculo puro para Análisis de Precios Unitarios (APU) y Cuadros Auxiliares.

Reglas de diseño:
- Cero dependencias de interfaz gráfica (PySide6 / Matplotlib).
- Precisión financiera exacta mediante ``decimal.Decimal`` y redondeo ``ROUND_HALF_UP``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal, ROUND_HALF_UP
from typing import Iterable, Literal

CERO = Decimal("0")
UNO = Decimal("1")
CIEN = Decimal("100")

GrupoComponente = Literal["EQ", "MO", "MAT", "TR", "SUB"]
TipoRendimiento = Literal["DIRECTO", "FACTOR", "HORARIO"]


def redondear(valor: Decimal, decimales: int = 2) -> Decimal:
    """Redondea un ``Decimal`` con criterio comercial estándar (``ROUND_HALF_UP``)."""
    cuanto = Decimal("1").scaleb(-decimales)
    return valor.quantize(cuanto, rounding=ROUND_HALF_UP)


# ============================================================================
# CUADROS AUXILIARES (EQUIPO, MANO DE OBRA, TRANSPORTE)
# ============================================================================


@dataclass(frozen=True)
class PartidaAuxiliar:
    """Ítem individual de un cuadro auxiliar (costo horario de equipo o beneficio MO)."""

    descripcion: str
    valor: Decimal


@dataclass(frozen=True)
class ResultadoAuxiliarManoObra:
    """Resultado del cálculo de salario real horario de una categoría de mano de obra."""

    salario_ley: Decimal
    total_adicionales: Decimal
    transporte: Decimal
    costo_mensual_total: Decimal
    horas_laborables: Decimal
    salario_real_hora: Decimal


@dataclass(frozen=True)
class ResultadoAuxiliarTransporte:
    """Resultado del cuadro auxiliar de transporte por ciclo."""

    tiempo_ciclo_min: Decimal
    ciclos_por_hora: Decimal
    rendimiento_horario: Decimal
    costo_unitario_transporte: Decimal


def calcular_auxiliar_equipo(
    partidas: Iterable[PartidaAuxiliar],
    decimales: int = 4,
) -> Decimal:
    """Calcula el costo horario total de un equipo sumando sus partidas auxiliares."""
    total = sum((p.valor for p in partidas), CERO)
    if total < CERO:
        raise ValueError("El costo horario auxiliar de equipo no puede ser negativo.")
    return redondear(total, decimales)


def calcular_auxiliar_mano_obra(
    salario_ley: Decimal,
    adicionales: Iterable[PartidaAuxiliar],
    transporte: Decimal = CERO,
    horas_laborables: Decimal = Decimal("160"),
    decimales: int = 4,
) -> ResultadoAuxiliarManoObra:
    """Calcula el salario real por hora de una categoría de mano de obra."""
    if horas_laborables <= CERO:
        raise ValueError("Las horas laborables mensuales deben ser mayores que cero.")
    if salario_ley < CERO or transporte < CERO:
        raise ValueError("El salario de ley y el transporte no pueden ser negativos.")

    total_adicionales = sum((a.valor for a in adicionales), CERO)
    costo_mensual = salario_ley + total_adicionales + transporte
    salario_hora = redondear(costo_mensual / horas_laborables, decimales)

    return ResultadoAuxiliarManoObra(
        salario_ley=salario_ley,
        total_adicionales=total_adicionales,
        transporte=transporte,
        costo_mensual_total=redondear(costo_mensual, decimales),
        horas_laborables=horas_laborables,
        salario_real_hora=salario_hora,
    )


def calcular_auxiliar_transporte(
    tarifa_horaria_equipo: Decimal,
    capacidad: Decimal,
    tiempo_util_min: Decimal,
    velocidad_km_h: Decimal,
    distancia_km: Decimal,
    tiempo_fijo_min: Decimal,
    factor_compactacion: Decimal = UNO,
    decimales: int = 4,
) -> ResultadoAuxiliarTransporte:
    """Calcula el rendimiento horario y costo unitario de transporte por ciclo ida y vuelta.

    Fórmula:
        tiempo_viaje_min = (2 * distancia_km / velocidad_km_h) * 60
        tiempo_ciclo_min = tiempo_fijo_min + tiempo_viaje_min
        ciclos_por_hora  = tiempo_util_min / tiempo_ciclo_min
        rendimiento      = capacidad * ciclos_por_hora * factor_compactacion
        costo_unitario   = tarifa_horaria_equipo / rendimiento
    """
    if tarifa_horaria_equipo < CERO:
        raise ValueError("La tarifa horaria del equipo no puede ser negativa.")
    if capacidad <= CERO or tiempo_util_min <= CERO or velocidad_km_h <= CERO:
        raise ValueError("Capacidad, tiempo útil y velocidad deben ser mayores que cero.")
    if distancia_km < CERO or tiempo_fijo_min < CERO or factor_compactacion <= CERO:
        raise ValueError("Distancia y tiempo fijo deben ser >= 0 y compactación > 0.")

    tiempo_viaje_min = (Decimal("2") * distancia_km / velocidad_km_h) * Decimal("60")
    tiempo_ciclo_min = tiempo_fijo_min + tiempo_viaje_min
    if tiempo_ciclo_min <= CERO:
        raise ValueError("El tiempo de ciclo debe ser mayor que cero.")

    ciclos_hora = tiempo_util_min / tiempo_ciclo_min
    rendimiento = capacidad * ciclos_hora * factor_compactacion
    costo_unitario = tarifa_horaria_equipo / rendimiento

    return ResultadoAuxiliarTransporte(
        tiempo_ciclo_min=redondear(tiempo_ciclo_min, decimales),
        ciclos_por_hora=redondear(ciclos_hora, decimales),
        rendimiento_horario=redondear(rendimiento, decimales),
        costo_unitario_transporte=redondear(costo_unitario, decimales),
    )


# ============================================================================
# ANÁLISIS DE PRECIOS UNITARIOS (APU)
# ============================================================================


@dataclass(frozen=True)
class LineaApuEntrada:
    """Componente de entrada para el cálculo de un APU."""

    codigo_recurso: str
    descripcion: str
    unidad: str
    grupo: GrupoComponente
    cantidad: Decimal
    tarifa: Decimal
    rendimiento: Decimal = UNO
    tipo_rendimiento: TipoRendimiento = "DIRECTO"


@dataclass(frozen=True)
class LineaApuCalculada:
    """Línea de detalle de un APU con cantidad efectiva y costo parcial calculado."""

    codigo_recurso: str
    descripcion: str
    unidad: str
    grupo: GrupoComponente
    cantidad: Decimal
    rendimiento: Decimal
    tipo_rendimiento: TipoRendimiento
    cantidad_efectiva: Decimal
    tarifa: Decimal
    costo_parcial: Decimal


@dataclass(frozen=True)
class ResultadoApu:
    """Desglose completo de un Análisis de Precio Unitario."""

    codigo: str
    descripcion: str
    unidad: str
    lineas: list[LineaApuCalculada] = field(default_factory=list)
    subtotal_equipo: Decimal = CERO
    subtotal_mano_obra: Decimal = CERO
    subtotal_materiales: Decimal = CERO
    subtotal_transporte: Decimal = CERO
    subtotal_subanalisis: Decimal = CERO
    costo_directo: Decimal = CERO
    porcentaje_indirectos: Decimal = CERO
    costo_indirecto: Decimal = CERO
    precio_unitario: Decimal = CERO


def calcular_precio_unitario(
    costo_directo: Decimal,
    porcentaje_indirectos: Decimal = CERO,
    decimales: int = 2,
) -> tuple[Decimal, Decimal]:
    """Calcula el costo indirecto y el precio unitario con un único redondeo.

    Fórmula canónica de SISPRU, compartida por el APU y el Presupuesto:

        precio_unitario = redondear(costo_directo * (1 + porcentaje / 100), decimales)
        costo_indirecto = precio_unitario - costo_directo

    El costo indirecto se deriva como residuo para que ``costo_directo +
    costo_indirecto`` coincida exactamente con el precio unitario mostrado,
    sin doble redondeo ni divergencia entre módulos.

    Args:
        costo_directo: costo directo unitario ya calculado.
        porcentaje_indirectos: porcentaje de costos indirectos (0 a 100 o más).
        decimales: decimales del precio unitario (habitualmente 2).

    Returns:
        Tupla ``(costo_indirecto, precio_unitario)``.

    Raises:
        ValueError: si el costo directo o el porcentaje son negativos.
    """
    if costo_directo < CERO:
        raise ValueError("El costo directo no puede ser negativo.")
    if porcentaje_indirectos < CERO:
        raise ValueError("El porcentaje de costos indirectos no puede ser negativo.")

    precio_unitario = redondear(
        costo_directo * (UNO + porcentaje_indirectos / CIEN), decimales
    )
    return precio_unitario - costo_directo, precio_unitario


def calcular_cantidad_efectiva(
    cantidad: Decimal,
    rendimiento: Decimal,
    tipo_rendimiento: TipoRendimiento,
) -> Decimal:
    """Determina la cantidad efectiva por unidad de rubro según el modo de rendimiento.

    - ``DIRECTO``: ``cantidad`` (típico en materiales y transporte).
    - ``FACTOR``: ``cantidad * rendimiento`` (rendimiento expresado en h/unidad).
    - ``HORARIO``: ``cantidad / rendimiento`` (rendimiento expresado en unidades/hora).
    """
    if cantidad < CERO:
        raise ValueError("La cantidad del componente no puede ser negativa.")
    if tipo_rendimiento == "DIRECTO":
        return cantidad
    if tipo_rendimiento == "FACTOR":
        if rendimiento < CERO:
            raise ValueError("El rendimiento factor no puede ser negativo.")
        return cantidad * rendimiento
    if tipo_rendimiento == "HORARIO":
        if rendimiento <= CERO:
            raise ValueError("El rendimiento horario debe ser mayor que cero.")
        return cantidad / rendimiento
    raise ValueError(f"Tipo de rendimiento no soportado: {tipo_rendimiento}")


def calcular_apu(
    codigo: str,
    descripcion: str,
    unidad: str,
    componentes: Iterable[LineaApuEntrada],
    porcentaje_indirectos: Decimal = CERO,
    decimales_parciales: int = 4,
    decimales_total: int = 2,
) -> ResultadoApu:
    """Calcula el desglose completo de un APU (costos directos, indirectos y precio unitario)."""
    if porcentaje_indirectos < CERO:
        raise ValueError("El porcentaje de costos indirectos no puede ser negativo.")

    lineas_calculadas: list[LineaApuCalculada] = []
    acumulados: dict[str, Decimal] = {
        "EQ": CERO,
        "MO": CERO,
        "MAT": CERO,
        "TR": CERO,
        "SUB": CERO,
    }

    for comp in componentes:
        if comp.tarifa < CERO:
            raise ValueError(
                f"La tarifa del recurso '{comp.codigo_recurso}' no puede ser negativa."
            )
        cant_efectiva = calcular_cantidad_efectiva(
            comp.cantidad, comp.rendimiento, comp.tipo_rendimiento
        )
        costo_parcial = redondear(cant_efectiva * comp.tarifa, decimales_parciales)
        acumulados[comp.grupo] += costo_parcial
        lineas_calculadas.append(
            LineaApuCalculada(
                codigo_recurso=comp.codigo_recurso,
                descripcion=comp.descripcion,
                unidad=comp.unidad,
                grupo=comp.grupo,
                cantidad=comp.cantidad,
                rendimiento=comp.rendimiento,
                tipo_rendimiento=comp.tipo_rendimiento,
                cantidad_efectiva=cant_efectiva,
                tarifa=comp.tarifa,
                costo_parcial=costo_parcial,
            )
        )

    sub_eq = redondear(acumulados["EQ"], decimales_parciales)
    sub_mo = redondear(acumulados["MO"], decimales_parciales)
    sub_mat = redondear(acumulados["MAT"], decimales_parciales)
    sub_tr = redondear(acumulados["TR"], decimales_parciales)
    sub_sub = redondear(acumulados["SUB"], decimales_parciales)

    costo_directo = redondear(
        sub_eq + sub_mo + sub_mat + sub_tr + sub_sub, decimales_parciales
    )
    costo_indirecto, precio_unitario = calcular_precio_unitario(
        costo_directo, porcentaje_indirectos, decimales_total
    )

    return ResultadoApu(
        codigo=codigo,
        descripcion=descripcion,
        unidad=unidad,
        lineas=lineas_calculadas,
        subtotal_equipo=sub_eq,
        subtotal_mano_obra=sub_mo,
        subtotal_materiales=sub_mat,
        subtotal_transporte=sub_tr,
        subtotal_subanalisis=sub_sub,
        costo_directo=costo_directo,
        porcentaje_indirectos=porcentaje_indirectos,
        costo_indirecto=costo_indirecto,
        precio_unitario=precio_unitario,
    )


@dataclass(frozen=True)
class DefinicionApu:
    """Definición completa de un APU en catálogo para resolución recursiva de subanálisis."""

    codigo: str
    descripcion: str
    unidad: str
    componentes: list[LineaApuEntrada]


def resolver_apu_con_subanalisis(
    codigo_objetivo: str,
    catalogo_apus: dict[str, DefinicionApu],
    porcentaje_indirectos: Decimal = CERO,
    decimales_parciales: int = 4,
    decimales_total: int = 2,
    _pila_visitados: frozenset[str] = frozenset(),
) -> ResultadoApu:
    """Resuelve un APU que puede incluir otros APUs como componentes de grupo ``SUB``.

    Detecta ciclos infinitos (A -> B -> A) y lanza ``ValueError`` explícito.
    """
    if codigo_objetivo not in catalogo_apus:
        raise KeyError(f"No se encontró el APU '{codigo_objetivo}' en el catálogo.")
    if codigo_objetivo in _pila_visitados:
        raise ValueError(
            f"Referencia circular detectada al resolver subanálisis '{codigo_objetivo}'."
        )

    definicion = catalogo_apus[codigo_objetivo]
    nueva_pila = _pila_visitados | {codigo_objetivo}

    componentes_resueltos: list[LineaApuEntrada] = []
    for comp in definicion.componentes:
        if comp.grupo == "SUB" and comp.codigo_recurso in catalogo_apus:
            sub_res = resolver_apu_con_subanalisis(
                comp.codigo_recurso,
                catalogo_apus,
                porcentaje_indirectos=CERO,
                decimales_parciales=decimales_parciales,
                decimales_total=decimales_parciales,
                _pila_visitados=nueva_pila,
            )
            componentes_resueltos.append(
                LineaApuEntrada(
                    codigo_recurso=comp.codigo_recurso,
                    descripcion=comp.descripcion or sub_res.descripcion,
                    unidad=comp.unidad or sub_res.unidad,
                    grupo="SUB",
                    cantidad=comp.cantidad,
                    tarifa=sub_res.costo_directo,
                    rendimiento=comp.rendimiento,
                    tipo_rendimiento=comp.tipo_rendimiento,
                )
            )
        else:
            componentes_resueltos.append(comp)

    return calcular_apu(
        codigo=definicion.codigo,
        descripcion=definicion.descripcion,
        unidad=definicion.unidad,
        componentes=componentes_resueltos,
        porcentaje_indirectos=porcentaje_indirectos,
        decimales_parciales=decimales_parciales,
        decimales_total=decimales_total,
    )
