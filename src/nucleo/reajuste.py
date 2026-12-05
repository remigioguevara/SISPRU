"""Motor de cálculo puro para Fórmulas Polinómicas (SERCOP/INEC) y Planillas de Reajuste."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable, Literal

from src.nucleo.apu import CERO, CIEN, UNO, redondear

# Constantes normativas vigentes (LOSNCP reformada al 30-03-2026 y RGLOSNCP D.E. 193, 28-10-2025)
TOPE_INFIMA_CUANTIA_USD = Decimal("10000.00")  # LOSNCP Art. 52.1
UMBRAL_DESAGREGACION_TECNOLOGICA_USD = Decimal("1000000.00")  # LOSNCP Art. 71
DIAS_ANTERIORES_FECHA_BASE_B0 = 30  # RGLOSNCP Art. 382
TASA_MULTA_DIARIA_DEFECTO = Decimal("0.001")  # RGLOSNCP Art. 375 (1 x 1.000)
TOPE_DIFERENCIA_CANTIDADES_PCT = Decimal("5.00")  # LOSNCP Art. 88
TOPE_ORDENES_TRABAJO_PCT = Decimal("2.00")  # LOSNCP Art. 89
TOPE_CONTRATOS_COMPLEMENTARIOS_PCT = Decimal("8.00")  # RGLOSNCP Art. 387
TOPE_ACUMULADO_VARIACIONES_OBRA_PCT = Decimal("15.00")  # LOSNCP Art. 87
TOPE_EXCEPCIONAL_CGE_PCT = Decimal("35.00")  # LOSNCP Art. 87 (con informe previo CGE)

EstadoReajuste = Literal["PROVISIONAL", "DEFINITIVA", "RENUNCIADO"]
CausaRetraso = Literal[
    "NINGUNA",
    "IMPUTABLE_CONTRATISTA",
    "NO_IMPUTABLE_CONTRATISTA",
    "MORA_ENTIDAD",
]


@dataclass(frozen=True)
class TerminoFormulaEntrada:
    """Costo directo agregado asociado a un término de la fórmula polinómica."""

    termino: str  # Ej: B, C, D, ..., X
    descripcion: str
    costo_directo: Decimal


@dataclass(frozen=True)
class TerminoFormulaCalculado:
    """Coeficiente calculado de un término de la fórmula polinómica."""

    termino: str
    descripcion: str
    costo_directo: Decimal
    coeficiente: Decimal


@dataclass(frozen=True)
class ResultadoFormulaPolinomica:
    """Fórmula polinómica normalizada con suma exacta de coeficientes igual a 1.000."""

    terminos: list[TerminoFormulaCalculado]
    costo_directo_total: Decimal
    suma_coeficientes: Decimal


@dataclass(frozen=True)
class TerminoReajusteEntrada:
    """Parámetros de un término para calcular el factor de reajuste Fr."""

    termino: str
    coeficiente: Decimal
    indice_base: Decimal
    indice_actual: Decimal


@dataclass(frozen=True)
class ResultadoReajuste:
    """Resultado del cálculo del factor de reajuste Fr y monto reajustado Pr."""

    valor_planilla_base: Decimal
    factor_reajuste: Decimal
    valor_reajustado: Decimal
    monto_reajuste: Decimal
    detalle_terminos: dict[str, Decimal] = field(default_factory=dict)


@dataclass(frozen=True)
class ItemPlanillaEntrada:
    """Línea de avance ejecutado en una planilla."""

    codigo: str
    descripcion: str
    cantidad_ejecutada: Decimal
    precio_unitario: Decimal


@dataclass(frozen=True)
class DescuentoEntrada:
    """Descuento o amortización aplicable a una planilla (anticipo, retención, multa)."""

    descripcion: str
    porcentaje: Decimal = CERO
    monto_fijo: Decimal = CERO


@dataclass(frozen=True)
class ResultadoPlanilla:
    """Liquidación económica completa de una planilla de ejecución."""

    subtotal_ejecutado: Decimal
    valor_reajuste: Decimal
    subtotal_con_reajuste: Decimal
    descuentos_detalle: list[tuple[str, Decimal]]
    total_descuentos: Decimal
    liquido_a_pagar: Decimal


def calcular_coeficientes_polinomica(
    terminos: Iterable[TerminoFormulaEntrada],
    decimales: int = 3,
    termino_ajuste: str | None = None,
) -> ResultadoFormulaPolinomica:
    """Calcula los coeficientes B0..Bn asegurando suma exacta = 1.000 (norma SERCOP).

    El residuo de redondeo se absorbe en ``termino_ajuste`` (por ejemplo ``"X"``) si existe,
    o en el término de mayor costo directo.
    """
    lista = list(terminos)
    if not lista:
        raise ValueError("Debe proporcionar al menos un término para la fórmula polinómica.")
    for t in lista:
        if t.costo_directo < CERO:
            raise ValueError(f"El costo directo del término '{t.termino}' no puede ser negativo.")

    total = sum((t.costo_directo for t in lista), CERO)
    if total <= CERO:
        raise ValueError("El costo directo total debe ser mayor que cero.")

    coefs_crudos = [redondear(t.costo_directo / total, decimales) for t in lista]
    suma_actual = sum(coefs_crudos, CERO)
    residuo = UNO - suma_actual

    if residuo != CERO:
        preferidos: list[int] = []
        if termino_ajuste is not None:
            preferidos = [i for i, t in enumerate(lista) if t.termino == termino_ajuste]
        resto = sorted(
            (i for i in range(len(lista)) if i not in preferidos),
            key=lambda i: coefs_crudos[i],
            reverse=True,
        )

        ajustado_ok = False
        for i in preferidos + resto:
            ajustado = redondear(coefs_crudos[i] + residuo, decimales)
            if CERO <= ajustado <= UNO:
                coefs_crudos[i] = ajustado
                ajustado_ok = True
                break
        if not ajustado_ok:
            raise ValueError(
                "El residuo de redondeo no se puede absorber sin generar un "
                "coeficiente fuera del rango [0, 1]; revise el número de términos."
            )

    calculados = [
        TerminoFormulaCalculado(
            termino=t.termino,
            descripcion=t.descripcion,
            costo_directo=t.costo_directo,
            coeficiente=c,
        )
        for t, c in zip(lista, coefs_crudos)
    ]
    for calculado in calculados:
        if calculado.coeficiente < CERO or calculado.coeficiente > UNO:
            raise ValueError(
                f"El coeficiente del término '{calculado.termino}' quedó fuera del "
                f"rango [0, 1]: {calculado.coeficiente}."
            )
    suma_final = sum((c.coeficiente for c in calculados), CERO)

    return ResultadoFormulaPolinomica(
        terminos=calculados,
        costo_directo_total=total,
        suma_coeficientes=suma_final,
    )


def calcular_reajuste_precios(
    valor_planilla_base: Decimal,
    terminos: Iterable[TerminoReajusteEntrada],
    tolerancia_suma: Decimal = Decimal("0.001"),
    decimales_factor: int = 6,
    decimales_monto: int = 2,
) -> ResultadoReajuste:
    """Calcula Pr = P0 * sum(p_i * I1_i / I0_i) y el reajuste neto R = Pr - P0."""
    if valor_planilla_base < CERO:
        raise ValueError("El valor base de la planilla no puede ser negativo.")

    lista = list(terminos)
    if not lista:
        raise ValueError("Se requiere al menos un término para calcular el reajuste.")

    suma_coefs = sum((t.coeficiente for t in lista), CERO)
    if abs(suma_coefs - UNO) > tolerancia_suma:
        raise ValueError(
            f"La suma de coeficientes de la fórmula polinómica ({suma_coefs}) difiere de 1.000."
        )

    factor = CERO
    detalle: dict[str, Decimal] = {}
    for t in lista:
        if t.indice_base <= CERO:
            raise ValueError(
                f"El índice base (I0) del término '{t.termino}' debe ser mayor que cero."
            )
        if t.indice_actual < CERO:
            raise ValueError(
                f"El índice actual (I1) del término '{t.termino}' no puede ser negativo."
            )
        aporte = t.coeficiente * (t.indice_actual / t.indice_base)
        detalle[t.termino] = redondear(aporte, decimales_factor)
        factor += aporte

    factor_redondeado = redondear(factor, decimales_factor)
    valor_reajustado = redondear(valor_planilla_base * factor_redondeado, decimales_monto)
    monto_reajuste = redondear(valor_reajustado - valor_planilla_base, decimales_monto)

    return ResultadoReajuste(
        valor_planilla_base=redondear(valor_planilla_base, decimales_monto),
        factor_reajuste=factor_redondeado,
        valor_reajustado=valor_reajustado,
        monto_reajuste=monto_reajuste,
        detalle_terminos=detalle,
    )


def calcular_planilla(
    items: Iterable[ItemPlanillaEntrada],
    valor_reajuste: Decimal = CERO,
    descuentos: Iterable[DescuentoEntrada] = (),
    decimales_monto: int = 2,
) -> ResultadoPlanilla:
    """Liquida una planilla de avance de obra aplicando reajuste y descuentos."""
    subtotal = CERO
    for item in items:
        if item.cantidad_ejecutada < CERO or item.precio_unitario < CERO:
            raise ValueError(
                f"Cantidad y precio unitario del rubro '{item.codigo}' deben ser >= 0."
            )
        subtotal += redondear(item.cantidad_ejecutada * item.precio_unitario, decimales_monto)

    subtotal = redondear(subtotal, decimales_monto)
    subtotal_con_reajuste = redondear(subtotal + valor_reajuste, decimales_monto)

    detalle_desc: list[tuple[str, Decimal]] = []
    total_desc = CERO
    for desc in descuentos:
        monto_pct = (
            redondear(subtotal * (desc.porcentaje / CIEN), decimales_monto)
            if desc.porcentaje > CERO
            else CERO
        )
        monto_item = redondear(monto_pct + desc.monto_fijo, decimales_monto)
        detalle_desc.append((desc.descripcion, monto_item))
        total_desc += monto_item

    total_desc = redondear(total_desc, decimales_monto)
    liquido = redondear(subtotal_con_reajuste - total_desc, decimales_monto)

    return ResultadoPlanilla(
        subtotal_ejecutado=subtotal,
        valor_reajuste=redondear(valor_reajuste, decimales_monto),
        subtotal_con_reajuste=subtotal_con_reajuste,
        descuentos_detalle=detalle_desc,
        total_descuentos=total_desc,
        liquido_a_pagar=liquido,
    )


@dataclass(frozen=True)
class CategoriaCuadrillaEntrada:
    """Categoría de mano de obra participante en la Cuadrilla Tipo (término B)."""

    descripcion_categoria: str
    costo_directo: Decimal
    salario_ley: Decimal = CERO
    salario_efectivo: Decimal = CERO


@dataclass(frozen=True)
class CategoriaCuadrillaCalculada:
    """Coeficiente normalizado de una categoría dentro de la Cuadrilla Tipo."""

    descripcion_categoria: str
    costo_directo: Decimal
    salario_ley: Decimal
    salario_efectivo: Decimal
    coeficiente: Decimal


@dataclass(frozen=True)
class ResultadoCuadrillaTipo:
    """Cuadrilla Tipo de Mano de Obra con suma exacta de coeficientes = 1.000."""

    categorias: list[CategoriaCuadrillaCalculada]
    costo_directo_total_mo: Decimal
    suma_coeficientes: Decimal


def calcular_cuadrilla_tipo(
    categorias: Iterable[CategoriaCuadrillaEntrada],
    decimales: int = 3,
) -> ResultadoCuadrillaTipo:
    """Calcula los coeficientes de la Cuadrilla Tipo garantizando suma exacta = 1.000."""
    lista = list(categorias)
    if not lista:
        raise ValueError("Debe proporcionar al menos una categoría para la Cuadrilla Tipo.")
    total = sum((c.costo_directo for c in lista), CERO)
    if total <= CERO:
        raise ValueError("El costo directo total de mano de obra debe ser mayor que cero.")

    coefs = [redondear(c.costo_directo / total, decimales) for c in lista]
    residuo = UNO - sum(coefs, CERO)
    if residuo != CERO:
        idx_mayor = max(range(len(lista)), key=lambda i: lista[i].costo_directo)
        coefs[idx_mayor] = redondear(coefs[idx_mayor] + residuo, decimales)

    calculadas = [
        CategoriaCuadrillaCalculada(
            descripcion_categoria=c.descripcion_categoria,
            costo_directo=c.costo_directo,
            salario_ley=c.salario_ley,
            salario_efectivo=c.salario_efectivo,
            coeficiente=k,
        )
        for c, k in zip(lista, coefs)
    ]
    return ResultadoCuadrillaTipo(
        categorias=calculadas,
        costo_directo_total_mo=total,
        suma_coeficientes=sum((c.coeficiente for c in calculadas), CERO),
    )


# ---------------------------------------------------------------------------
# Fase 11A — Motor Normativo Vigente (LOSNCP 2025-2026 / RGLOSNCP D.E. 193)
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ResultadoProcedimientoObra:
    """Clasificación normativa del procedimiento de contratación de obra pública."""

    presupuesto_referencial: Decimal
    procedimiento_sugerido: str
    requiere_desagregacion_tecnologica: bool
    observaciones: list[str]


@dataclass(frozen=True)
class ResultadoPlanillaNormativa:
    """Liquidación normativa de planilla con P0 neto de anticipo (RGLOSNCP Arts. 382/388/389)."""

    subtotal_ejecutado: Decimal
    porcentaje_anticipo: Decimal
    amortizacion_anticipo: Decimal
    valor_base_p0: Decimal
    factor_reajuste: Decimal
    valor_reajustado_pr: Decimal
    valor_reajuste: Decimal
    estado_reajuste: EstadoReajuste
    otros_descuentos_detalle: list[tuple[str, Decimal]]
    total_otros_descuentos: Decimal
    liquido_a_pagar: Decimal


@dataclass(frozen=True)
class ResultadoReliquidacion:
    """Reliquidación de reajuste provisional frente a índices definitivos INEC (Art. 386)."""

    valor_base_p0: Decimal
    reajuste_provisional_pagado: Decimal
    factor_definitivo: Decimal
    reajuste_definitivo: Decimal
    diferencia_a_liquidar: Decimal
    renuncia_reajuste: bool


@dataclass(frozen=True)
class ResultadoEvaluacionMora:
    """Resultado de reajuste evaluado frente al cumplimiento del cronograma (Arts. 385 y 390)."""

    valor_programado_periodo: Decimal
    valor_ejecutado_periodo: Decimal
    brecha_cumplimiento: Decimal
    causa_retraso: CausaRetraso
    regimen_aplicado: str
    reajuste: ResultadoReajuste


@dataclass(frozen=True)
class ResultadoMulta:
    """Cálculo auditable de multa contractual (RGLOSNCP Art. 375: 1 x 1.000 por día)."""

    monto_obligacion_incumplida: Decimal
    dias_retraso: int
    tasa_diaria: Decimal
    monto_multa: Decimal


@dataclass(frozen=True)
class ResultadoVariacionesObra:
    """Control de topes legales de variaciones en contratos de obra (LOSNCP Arts. 87-89)."""

    monto_contrato_principal: Decimal
    monto_diferencia_cantidades: Decimal
    pct_diferencia_cantidades: Decimal
    monto_ordenes_trabajo: Decimal
    pct_ordenes_trabajo: Decimal
    monto_contratos_complementarios: Decimal
    pct_contratos_complementarios: Decimal
    monto_total_variaciones: Decimal
    pct_total_variaciones: Decimal
    cumple_topes_ordinarios: bool
    requiere_informe_previo_cge: bool
    excede_tope_absoluto: bool
    alertas: list[str]


def calcular_fecha_base_b0(fecha_cierre_oferta: date) -> date:
    """Determina la fecha base B0/I0: 30 días antes del cierre de ofertas (RGLOSNCP Art. 382)."""
    return fecha_cierre_oferta - timedelta(days=DIAS_ANTERIORES_FECHA_BASE_B0)


def evaluar_procedimiento_obra(
    presupuesto_referencial: Decimal,
    es_obra_publica: bool = True,
) -> ResultadoProcedimientoObra:
    """Clasifica el procedimiento aplicable según LOSNCP reformada (jun-2025 / mar-2026)."""
    if presupuesto_referencial < CERO:
        raise ValueError("El presupuesto referencial no puede ser negativo.")

    pr = redondear(presupuesto_referencial, 2)
    observaciones: list[str] = []

    if not es_obra_publica:
        return ResultadoProcedimientoObra(
            presupuesto_referencial=pr,
            procedimiento_sugerido="OBRA_PRIVADA",
            requiere_desagregacion_tecnologica=False,
            observaciones=["Proyecto bajo régimen privado (sin sujeción a topes LOSNCP)."],
        )

    if pr <= TOPE_INFIMA_CUANTIA_USD:
        procedimiento = "INFIMA_CUANTIA"
        observaciones.append(
            f"Cuantía <= USD {TOPE_INFIMA_CUANTIA_USD:.2f}: procede Ínfima Cuantía (LOSNCP Art. 52.1)."
        )
    else:
        procedimiento = "LICITACION_OBRA"
        observaciones.append(
            "Cuantía > USD 10000.00: procede Licitación de Obra (Arts. 50-52 Cotización/Menor Cuantía derogados en R.O. Supl. 68, 26-06-2025)."
        )

    requiere_dt = pr >= UMBRAL_DESAGREGACION_TECNOLOGICA_USD
    if requiere_dt:
        observaciones.append(
            f"Presupuesto >= USD {UMBRAL_DESAGREGACION_TECNOLOGICA_USD:.2f}: Estudio de Desagregación Tecnológica obligatorio (LOSNCP Art. 71)."
        )

    return ResultadoProcedimientoObra(
        presupuesto_referencial=pr,
        procedimiento_sugerido=procedimiento,
        requiere_desagregacion_tecnologica=requiere_dt,
        observaciones=observaciones,
    )


def calcular_reajuste_anticipo(
    monto_anticipo: Decimal,
    terminos: Iterable[TerminoReajusteEntrada],
    renuncia_reajuste: bool = False,
    tolerancia_suma: Decimal = Decimal("0.001"),
    decimales_factor: int = 6,
    decimales_monto: int = 2,
) -> ResultadoReajuste:
    """Calcula el reajuste independiente del anticipo a su fecha de pago (RGLOSNCP Arts. 382 y 389)."""
    if monto_anticipo < CERO:
        raise ValueError("El monto del anticipo no puede ser negativo.")
    base = redondear(monto_anticipo, decimales_monto)
    if renuncia_reajuste:
        return ResultadoReajuste(
            valor_planilla_base=base,
            factor_reajuste=UNO,
            valor_reajustado=base,
            monto_reajuste=redondear(CERO, decimales_monto),
            detalle_terminos={},
        )
    return calcular_reajuste_precios(
        valor_planilla_base=base,
        terminos=terminos,
        tolerancia_suma=tolerancia_suma,
        decimales_factor=decimales_factor,
        decimales_monto=decimales_monto,
    )


def calcular_planilla_normativa(
    items: Iterable[ItemPlanillaEntrada],
    porcentaje_anticipo: Decimal = CERO,
    factor_reajuste: Decimal = UNO,
    estado_reajuste: EstadoReajuste = "PROVISIONAL",
    renuncia_reajuste: bool = False,
    otros_descuentos: Iterable[DescuentoEntrada] = (),
    decimales_factor: int = 6,
    decimales_monto: int = 2,
) -> ResultadoPlanillaNormativa:
    """Liquida una planilla descontando primero el anticipo para obtener P0 neto (Arts. 382/388/389).

    Fórmula legal:
      - ``amortizacion_anticipo = subtotal_ejecutado * (porcentaje_anticipo / 100)``
      - ``P0 = subtotal_ejecutado - amortizacion_anticipo``
      - ``Pr = P0 * Fr`` (si no hay renuncia), ``R = Pr - P0``
      - ``liquido_a_pagar = P0 + R - total_otros_descuentos``
    """
    if porcentaje_anticipo < CERO or porcentaje_anticipo > CIEN:
        raise ValueError("El porcentaje de anticipo debe estar entre 0 y 100.")
    if factor_reajuste < CERO:
        raise ValueError("El factor de reajuste no puede ser negativo.")

    subtotal = CERO
    for item in items:
        if item.cantidad_ejecutada < CERO or item.precio_unitario < CERO:
            raise ValueError(
                f"Cantidad y precio unitario del rubro '{item.codigo}' deben ser >= 0."
            )
        subtotal += redondear(item.cantidad_ejecutada * item.precio_unitario, decimales_monto)

    subtotal = redondear(subtotal, decimales_monto)
    amortizacion = redondear(subtotal * (porcentaje_anticipo / CIEN), decimales_monto)
    valor_base_p0 = redondear(subtotal - amortizacion, decimales_monto)

    if renuncia_reajuste or estado_reajuste == "RENUNCIADO":
        estado_efectivo: EstadoReajuste = "RENUNCIADO"
        fr_aplicado = redondear(UNO, decimales_factor)
        valor_pr = valor_base_p0
        valor_reajuste = redondear(CERO, decimales_monto)
    else:
        estado_efectivo = estado_reajuste
        fr_aplicado = redondear(factor_reajuste, decimales_factor)
        valor_pr = redondear(valor_base_p0 * fr_aplicado, decimales_monto)
        valor_reajuste = redondear(valor_pr - valor_base_p0, decimales_monto)

    detalle_desc: list[tuple[str, Decimal]] = []
    total_otros = CERO
    for desc in otros_descuentos:
        monto_pct = (
            redondear(subtotal * (desc.porcentaje / CIEN), decimales_monto)
            if desc.porcentaje > CERO
            else CERO
        )
        monto_item = redondear(monto_pct + desc.monto_fijo, decimales_monto)
        detalle_desc.append((desc.descripcion, monto_item))
        total_otros += monto_item

    total_otros = redondear(total_otros, decimales_monto)
    liquido = redondear(valor_base_p0 + valor_reajuste - total_otros, decimales_monto)

    return ResultadoPlanillaNormativa(
        subtotal_ejecutado=subtotal,
        porcentaje_anticipo=redondear(porcentaje_anticipo, 2),
        amortizacion_anticipo=amortizacion,
        valor_base_p0=valor_base_p0,
        factor_reajuste=fr_aplicado,
        valor_reajustado_pr=valor_pr,
        valor_reajuste=valor_reajuste,
        estado_reajuste=estado_efectivo,
        otros_descuentos_detalle=detalle_desc,
        total_otros_descuentos=total_otros,
        liquido_a_pagar=liquido,
    )


def calcular_reliquidacion_reajuste(
    reajuste_provisional_pagado: Decimal,
    valor_base_p0: Decimal,
    terminos_definitivos: Iterable[TerminoReajusteEntrada],
    renuncia_reajuste: bool = False,
    tolerancia_suma: Decimal = Decimal("0.001"),
    decimales_factor: int = 6,
    decimales_monto: int = 2,
) -> ResultadoReliquidacion:
    """Liquida la diferencia entre el reajuste provisional y el definitivo (RGLOSNCP Arts. 384/386)."""
    if valor_base_p0 < CERO:
        raise ValueError("El valor base P0 no puede ser negativo.")
    base = redondear(valor_base_p0, decimales_monto)
    provisional = redondear(reajuste_provisional_pagado, decimales_monto)

    if renuncia_reajuste:
        definitivo = redondear(CERO, decimales_monto)
        factor_def = redondear(UNO, decimales_factor)
    else:
        res_def = calcular_reajuste_precios(
            valor_planilla_base=base,
            terminos=terminos_definitivos,
            tolerancia_suma=tolerancia_suma,
            decimales_factor=decimales_factor,
            decimales_monto=decimales_monto,
        )
        definitivo = res_def.monto_reajuste
        factor_def = res_def.factor_reajuste

    diferencia = redondear(definitivo - provisional, decimales_monto)
    return ResultadoReliquidacion(
        valor_base_p0=base,
        reajuste_provisional_pagado=provisional,
        factor_definitivo=factor_def,
        reajuste_definitivo=definitivo,
        diferencia_a_liquidar=diferencia,
        renuncia_reajuste=renuncia_reajuste,
    )


def evaluar_reajuste_con_mora(
    valor_programado_periodo: Decimal,
    valor_ejecutado_periodo: Decimal,
    valor_base_p0: Decimal,
    terminos_periodo_programado: Iterable[TerminoReajusteEntrada],
    terminos_periodo_ejecucion: Iterable[TerminoReajusteEntrada],
    causa_retraso: CausaRetraso = "NINGUNA",
    tolerancia_suma: Decimal = Decimal("0.001"),
    decimales_factor: int = 6,
    decimales_monto: int = 2,
) -> ResultadoEvaluacionMora:
    """Aplica RGLOSNCP Arts. 385 y 390 según cumplimiento del cronograma vigente.

    - Si existe retraso imputable al contratista, el reajuste se calcula únicamente con los
      índices del período en que debió ejecutar según el último cronograma aprobado.
    - Si el retraso no es imputable al contratista o existe mora de la entidad en el pago,
      se aplican los índices del mes de liquidación/pago efectivo.
    """
    if valor_programado_periodo < CERO or valor_ejecutado_periodo < CERO:
        raise ValueError("Los valores programado y ejecutado no pueden ser negativos.")

    brecha = redondear(valor_ejecutado_periodo - valor_programado_periodo, decimales_monto)

    if causa_retraso == "IMPUTABLE_CONTRATISTA":
        terminos_elegidos = terminos_periodo_programado
        regimen = "INDICES_CRONOGRAMA_VIGENTE (Mora imputable al contratista — Art. 385/390)"
    elif causa_retraso == "NO_IMPUTABLE_CONTRATISTA":
        terminos_elegidos = terminos_periodo_ejecucion
        regimen = "INDICES_MES_LIQUIDACION_PAGO (Retraso no imputable — Art. 390 inc. 1)"
    elif causa_retraso == "MORA_ENTIDAD":
        terminos_elegidos = terminos_periodo_ejecucion
        regimen = "INDICES_FECHA_PAGO_EFECTIVO (Mora de la entidad, sin intereses — Art. 390 inc. 3)"
    else:
        terminos_elegidos = terminos_periodo_ejecucion
        regimen = "INDICES_PERIODO_NORMAL (Cumplimiento conforme a cronograma)"

    reajuste = calcular_reajuste_precios(
        valor_planilla_base=valor_base_p0,
        terminos=terminos_elegidos,
        tolerancia_suma=tolerancia_suma,
        decimales_factor=decimales_factor,
        decimales_monto=decimales_monto,
    )
    return ResultadoEvaluacionMora(
        valor_programado_periodo=redondear(valor_programado_periodo, decimales_monto),
        valor_ejecutado_periodo=redondear(valor_ejecutado_periodo, decimales_monto),
        brecha_cumplimiento=brecha,
        causa_retraso=causa_retraso,
        regimen_aplicado=regimen,
        reajuste=reajuste,
    )


def calcular_multa_contractual(
    monto_obligacion_incumplida: Decimal,
    dias_retraso: int,
    tasa_diaria: Decimal = TASA_MULTA_DIARIA_DEFECTO,
    decimales_monto: int = 2,
) -> ResultadoMulta:
    """Calcula multa diaria de 1 x 1.000 sobre la obligación incumplida (RGLOSNCP Art. 375)."""
    if monto_obligacion_incumplida < CERO:
        raise ValueError("El monto de la obligación incumplida no puede ser negativo.")
    if dias_retraso < 0:
        raise ValueError("Los días de retraso no pueden ser negativos.")
    if tasa_diaria < CERO:
        raise ValueError("La tasa diaria de multa no puede ser negativa.")

    base = redondear(monto_obligacion_incumplida, decimales_monto)
    monto_multa = redondear(base * tasa_diaria * Decimal(dias_retraso), decimales_monto)
    return ResultadoMulta(
        monto_obligacion_incumplida=base,
        dias_retraso=dias_retraso,
        tasa_diaria=tasa_diaria,
        monto_multa=monto_multa,
    )


def evaluar_variaciones_obra(
    monto_contrato_principal: Decimal,
    monto_diferencia_cantidades: Decimal = CERO,
    monto_ordenes_trabajo: Decimal = CERO,
    monto_contratos_complementarios: Decimal = CERO,
    decimales_pct: int = 2,
    decimales_monto: int = 2,
) -> ResultadoVariacionesObra:
    """Valida los topes legales de variaciones en contratos de obra (LOSNCP Arts. 87-89, RGL Art. 387).

    Topes vigentes:
      - Diferencia en cantidades de obra (Art. 88): <= 5 %
      - Órdenes de trabajo / costo + porcentaje (Art. 89): <= 2 %
      - Contratos complementarios (RGLOSNCP Art. 387): <= 8 %
      - Acumulado total ordinario (Art. 87): <= 15 %
      - Excepcional con informe previo favorable CGE (Art. 87): hasta 35 %
    """
    if monto_contrato_principal <= CERO:
        raise ValueError("El monto del contrato principal debe ser mayor que cero.")
    for nombre, val in (
        ("diferencia de cantidades", monto_diferencia_cantidades),
        ("órdenes de trabajo", monto_ordenes_trabajo),
        ("contratos complementarios", monto_contratos_complementarios),
    ):
        if val < CERO:
            raise ValueError(f"El monto de {nombre} no puede ser negativo.")

    principal = redondear(monto_contrato_principal, decimales_monto)
    dif_cant = redondear(monto_diferencia_cantidades, decimales_monto)
    ord_trab = redondear(monto_ordenes_trabajo, decimales_monto)
    comp = redondear(monto_contratos_complementarios, decimales_monto)
    total_var = redondear(dif_cant + ord_trab + comp, decimales_monto)

    pct_dif_exacto = (dif_cant / principal) * CIEN
    pct_ord_exacto = (ord_trab / principal) * CIEN
    pct_comp_exacto = (comp / principal) * CIEN
    pct_total_exacto = (total_var / principal) * CIEN

    pct_dif = redondear(pct_dif_exacto, decimales_pct)
    pct_ord = redondear(pct_ord_exacto, decimales_pct)
    pct_comp = redondear(pct_comp_exacto, decimales_pct)
    pct_total = redondear(pct_total_exacto, decimales_pct)

    alertas: list[str] = []
    if pct_dif_exacto > TOPE_DIFERENCIA_CANTIDADES_PCT:
        alertas.append(
            f"Diferencia en cantidades ({pct_dif:.2f}%) excede el tope legal del {TOPE_DIFERENCIA_CANTIDADES_PCT:.2f}% (LOSNCP Art. 88)."
        )
    if pct_ord_exacto > TOPE_ORDENES_TRABAJO_PCT:
        alertas.append(
            f"Órdenes de trabajo ({pct_ord:.2f}%) exceden el tope legal del {TOPE_ORDENES_TRABAJO_PCT:.2f}% (LOSNCP Art. 89)."
        )
    if pct_comp_exacto > TOPE_CONTRATOS_COMPLEMENTARIOS_PCT:
        alertas.append(
            f"Contratos complementarios ({pct_comp:.2f}%) exceden el tope legal del {TOPE_CONTRATOS_COMPLEMENTARIOS_PCT:.2f}% (RGLOSNCP Art. 387)."
        )

    requiere_cge = False
    excede_absoluto = False
    if pct_total_exacto > TOPE_EXCEPCIONAL_CGE_PCT:
        excede_absoluto = True
        requiere_cge = True
        alertas.append(
            f"Variación acumulada ({pct_total:.2f}%) supera el límite máximo excepcional del {TOPE_EXCEPCIONAL_CGE_PCT:.2f}% (LOSNCP Art. 87): requiere terminación y nuevo proceso."
        )
    elif pct_total_exacto > TOPE_ACUMULADO_VARIACIONES_OBRA_PCT:
        requiere_cge = True
        alertas.append(
            f"Variación acumulada ({pct_total:.2f}%) supera el tope ordinario del {TOPE_ACUMULADO_VARIACIONES_OBRA_PCT:.2f}% (LOSNCP Art. 87): requiere informe previo favorable de la CGE."
        )

    cumple_ordinarios = (
        pct_dif_exacto <= TOPE_DIFERENCIA_CANTIDADES_PCT
        and pct_ord_exacto <= TOPE_ORDENES_TRABAJO_PCT
        and pct_comp_exacto <= TOPE_CONTRATOS_COMPLEMENTARIOS_PCT
        and pct_total_exacto <= TOPE_ACUMULADO_VARIACIONES_OBRA_PCT
    )

    return ResultadoVariacionesObra(
        monto_contrato_principal=principal,
        monto_diferencia_cantidades=dif_cant,
        pct_diferencia_cantidades=pct_dif,
        monto_ordenes_trabajo=ord_trab,
        pct_ordenes_trabajo=pct_ord,
        monto_contratos_complementarios=comp,
        pct_contratos_complementarios=pct_comp,
        monto_total_variaciones=total_var,
        pct_total_variaciones=pct_total,
        cumple_topes_ordinarios=cumple_ordinarios,
        requiere_informe_previo_cge=requiere_cge,
        excede_tope_absoluto=excede_absoluto,
        alertas=alertas,
    )
