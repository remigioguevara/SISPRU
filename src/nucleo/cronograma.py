"""Motor de cálculo puro para Calendario Laboral, Gantt, Cronograma Valorado y Curva S."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import date, timedelta
from decimal import Decimal
from typing import Iterable, Literal

from src.nucleo.apu import CERO, CIEN, UNO, redondear

TipoEnlace = Literal["FS", "SS", "FF", "SF"]


@dataclass(frozen=True)
class CalendarioLaboral:
    """Define días laborables de la semana y feriados de un proyecto."""

    dias_no_laborables_semana: frozenset[int] = field(
        default_factory=lambda: frozenset({5, 6})  # 5=sábado, 6=domingo
    )
    feriados: frozenset[date] = field(default_factory=frozenset)

    def es_laborable(self, fecha: date) -> bool:
        """Retorna True si la fecha es día laborable."""
        return (
            fecha.weekday() not in self.dias_no_laborables_semana
            and fecha not in self.feriados
        )

    def siguiente_laborable(self, fecha: date) -> date:
        """Devuelve la misma fecha si es laborable o el siguiente día hábil."""
        actual = fecha
        while not self.es_laborable(actual):
            actual += timedelta(days=1)
        return actual

    def sumar_dias_laborables(self, fecha_inicio: date, duracion_dias: int) -> date:
        """Calcula la fecha de finalización inclusiva tras ``duracion_dias`` hábiles."""
        if duracion_dias <= 0:
            raise ValueError("La duración en días laborables debe ser mayor que cero.")
        actual = self.siguiente_laborable(fecha_inicio)
        restantes = duracion_dias - 1
        while restantes > 0:
            actual += timedelta(days=1)
            if self.es_laborable(actual):
                restantes -= 1
        return actual

    def desplazar_dias_laborables(self, fecha: date, desplazamiento: int) -> date:
        """Desplaza una fecha un número positivo o negativo de días hábiles."""
        if desplazamiento == 0:
            return self.siguiente_laborable(fecha)
        paso = 1 if desplazamiento > 0 else -1
        restantes = abs(desplazamiento)
        actual = fecha
        while restantes > 0:
            actual += timedelta(days=paso)
            if self.es_laborable(actual):
                restantes -= 1
        return actual

    def listar_dias_laborables(self, inicio: date, fin: date) -> list[date]:
        """Retorna la lista ordenada de días laborables en el intervalo cerrado [inicio, fin]."""
        if fin < inicio:
            return []
        dias: list[date] = []
        actual = inicio
        while actual <= fin:
            if self.es_laborable(actual):
                dias.append(actual)
            actual += timedelta(days=1)
        return dias


@dataclass(frozen=True)
class ActividadEntrada:
    """Actividad de obra a programar en el cronograma."""

    codigo: str
    descripcion: str
    duracion_dias: int
    costo_total: Decimal
    fecha_inicio_fija: date | None = None


@dataclass(frozen=True)
class EnlaceEntrada:
    """Relación de precedencia entre dos actividades."""

    codigo_predecesora: str
    codigo_sucesora: str
    tipo: TipoEnlace = "FS"
    posposicion_dias: int = 0


@dataclass(frozen=True)
class ActividadProgramada:
    """Actividad con fechas de inicio y fin resueltas sobre el calendario laboral."""

    codigo: str
    descripcion: str
    fecha_inicio: date
    fecha_fin: date
    duracion_dias: int
    costo_total: Decimal
    holgura_dias: int = 0
    es_critica: bool = False


@dataclass(frozen=True)
class PeriodoValorado:
    """Punto de un período en el cronograma valorado y la Curva S."""

    numero_periodo: int
    etiqueta: str
    fecha_inicio: date
    fecha_fin: date
    monto_parcial: Decimal
    porcentaje_parcial: Decimal
    monto_acumulado: Decimal
    porcentaje_acumulado: Decimal


@dataclass(frozen=True)
class ResultadoCronograma:
    """Resultado integral de programación Gantt y Cronograma Valorado (Curva S)."""

    fecha_inicio_proyecto: date
    fecha_fin_proyecto: date
    duracion_total_laborable: int
    actividades: list[ActividadProgramada]
    periodos: list[PeriodoValorado]
    monto_total_programado: Decimal
    ruta_critica: list[str] = field(default_factory=list)


def _orden_topologico(
    codigos: list[str], enlaces: list[EnlaceEntrada]
) -> list[str]:
    """Ordena actividades por dependencias (Kahn) y detecta ciclos."""
    grado_entrada: dict[str, int] = {c: 0 for c in codigos}
    sucesoras: dict[str, list[str]] = {c: [] for c in codigos}

    for enl in enlaces:
        if enl.codigo_predecesora not in grado_entrada or enl.codigo_sucesora not in grado_entrada:
            raise ValueError(
                f"Enlace inválido entre '{enl.codigo_predecesora}' y '{enl.codigo_sucesora}'."
            )
        sucesoras[enl.codigo_predecesora].append(enl.codigo_sucesora)
        grado_entrada[enl.codigo_sucesora] += 1

    cola = [c for c in codigos if grado_entrada[c] == 0]
    orden: list[str] = []
    while cola:
        actual = cola.pop(0)
        orden.append(actual)
        for suc in sucesoras[actual]:
            grado_entrada[suc] -= 1
            if grado_entrada[suc] == 0:
                cola.append(suc)

    if len(orden) != len(codigos):
        raise ValueError("Se detectó una dependencia circular en los enlaces del cronograma.")
    return orden


def programar_actividades(
    fecha_inicio_proyecto: date,
    actividades: Iterable[ActividadEntrada],
    enlaces: Iterable[EnlaceEntrada] = (),
    calendario: CalendarioLaboral | None = None,
) -> list[ActividadProgramada]:
    """Resuelve fechas de inicio y fin de todas las actividades respetando precedencias."""
    cal = calendario or CalendarioLaboral()
    lista_act = list(actividades)
    if not lista_act:
        return []

    mapa_act = {a.codigo: a for a in lista_act}
    lista_enlaces = list(enlaces)
    enlaces_por_sucesora: dict[str, list[EnlaceEntrada]] = {a.codigo: [] for a in lista_act}
    for enl in lista_enlaces:
        enlaces_por_sucesora[enl.codigo_sucesora].append(enl)

    orden = _orden_topologico([a.codigo for a in lista_act], lista_enlaces)
    programadas: dict[str, ActividadProgramada] = {}
    inicio_base = cal.siguiente_laborable(fecha_inicio_proyecto)

    for codigo in orden:
        act = mapa_act[codigo]
        fecha_inicio = (
            cal.siguiente_laborable(act.fecha_inicio_fija)
            if act.fecha_inicio_fija is not None
            else inicio_base
        )

        for enl in enlaces_por_sucesora[codigo]:
            pred = programadas[enl.codigo_predecesora]
            if enl.tipo == "FS":
                candidata = cal.desplazar_dias_laborables(pred.fecha_fin, 1 + enl.posposicion_dias)
            elif enl.tipo == "SS":
                candidata = cal.desplazar_dias_laborables(pred.fecha_inicio, enl.posposicion_dias)
            elif enl.tipo == "FF":
                fin_req = cal.desplazar_dias_laborables(pred.fecha_fin, enl.posposicion_dias)
                candidata = cal.desplazar_dias_laborables(fin_req, -(act.duracion_dias - 1))
            elif enl.tipo == "SF":
                fin_req = cal.desplazar_dias_laborables(pred.fecha_inicio, enl.posposicion_dias)
                candidata = cal.desplazar_dias_laborables(fin_req, -(act.duracion_dias - 1))
            else:
                raise ValueError(f"Tipo de enlace no soportado: {enl.tipo}")

            if candidata > fecha_inicio:
                fecha_inicio = candidata

        fecha_fin = cal.sumar_dias_laborables(fecha_inicio, act.duracion_dias)
        programadas[codigo] = ActividadProgramada(
            codigo=act.codigo,
            descripcion=act.descripcion,
            fecha_inicio=fecha_inicio,
            fecha_fin=fecha_fin,
            duracion_dias=act.duracion_dias,
            costo_total=act.costo_total,
        )

    return [programadas[a.codigo] for a in lista_act]


def _holguras_por_actividad(
    prog: list[ActividadProgramada],
    enlaces: Iterable[EnlaceEntrada],
    cal: CalendarioLaboral,
) -> dict[str, int]:
    """Calcula la holgura en días laborables de cada actividad (CPM).

    La holgura es cuánto puede retrasarse una actividad sin mover el fin del
    proyecto. Se calcula sobre las fechas ya programadas: **no modifica ninguna
    fecha**, solo las clasifica.
    """
    if not prog:
        return {}
    inicio = min(a.fecha_inicio for a in prog)
    fin = max(a.fecha_fin for a in prog)
    dias = cal.listar_dias_laborables(inicio, fin)
    if not dias:
        return {}

    posicion = {dia: indice for indice, dia in enumerate(dias)}
    ultimo = len(dias) - 1
    desde = {a.codigo: posicion[a.fecha_inicio] for a in prog}
    hasta = {a.codigo: posicion[a.fecha_fin] for a in prog}
    duracion = {a.codigo: a.duracion_dias for a in prog}

    lista_enlaces = list(enlaces)
    sucesoras: dict[str, list[EnlaceEntrada]] = {a.codigo: [] for a in prog}
    for enlace in lista_enlaces:
        sucesoras[enlace.codigo_predecesora].append(enlace)

    orden = _orden_topologico([a.codigo for a in prog], lista_enlaces)
    holgura = {codigo: ultimo - hasta[codigo] for codigo in hasta}

    for codigo in reversed(orden):
        for enlace in sucesoras[codigo]:
            sucesora = enlace.codigo_sucesora
            inicio_tardio_sucesora = desde[sucesora] + holgura[sucesora]
            fin_tardio_sucesora = hasta[sucesora] + holgura[sucesora]
            posposicion = enlace.posposicion_dias
            if enlace.tipo == "FS":
                limite = inicio_tardio_sucesora - 1 - posposicion
            elif enlace.tipo == "SS":
                limite = inicio_tardio_sucesora - posposicion + duracion[codigo] - 1
            elif enlace.tipo == "FF":
                limite = fin_tardio_sucesora - posposicion
            else:  # SF
                limite = fin_tardio_sucesora - posposicion + duracion[codigo] - 1
            holgura[codigo] = min(holgura[codigo], limite - hasta[codigo])

    return {codigo: max(0, valor) for codigo, valor in holgura.items()}


def _generar_periodos_mensuales(inicio: date, fin: date) -> list[tuple[str, date, date]]:
    """Genera los límites de meses calendario que cubren el intervalo [inicio, fin]."""
    periodos: list[tuple[str, date, date]] = []
    anio, mes = inicio.year, inicio.month
    while True:
        primer_dia = date(anio, mes, 1)
        if mes == 12:
            siguiente_mes = date(anio + 1, 1, 1)
        else:
            siguiente_mes = date(anio, mes + 1, 1)
        ultimo_dia = siguiente_mes - timedelta(days=1)

        p_ini = max(primer_dia, inicio)
        p_fin = min(ultimo_dia, fin)
        periodos.append((f"{anio:04d}-{mes:02d}", p_ini, p_fin))

        if ultimo_dia >= fin:
            break
        anio, mes = siguiente_mes.year, siguiente_mes.month
    return periodos


def calcular_cronograma_valorado(
    fecha_inicio_proyecto: date,
    actividades: Iterable[ActividadEntrada],
    enlaces: Iterable[EnlaceEntrada] = (),
    calendario: CalendarioLaboral | None = None,
    decimales_monto: int = 2,
) -> ResultadoCronograma:
    """Genera programación Gantt y distribución valorada mensual (Curva S) con cuadre exacto."""
    cal = calendario or CalendarioLaboral()
    lista_enlaces = list(enlaces)
    prog = programar_actividades(fecha_inicio_proyecto, actividades, lista_enlaces, cal)
    if not prog:
        return ResultadoCronograma(
            fecha_inicio_proyecto=fecha_inicio_proyecto,
            fecha_fin_proyecto=fecha_inicio_proyecto,
            duracion_total_laborable=0,
            actividades=[],
            periodos=[],
            monto_total_programado=CERO,
        )

    holguras = _holguras_por_actividad(prog, lista_enlaces, cal)
    prog = [
        replace(
            actividad,
            holgura_dias=holguras.get(actividad.codigo, 0),
            es_critica=holguras.get(actividad.codigo, 0) == 0,
        )
        for actividad in prog
    ]

    inicio_real = min(a.fecha_inicio for a in prog)
    fin_real = max(a.fecha_fin for a in prog)
    duracion_total = len(cal.listar_dias_laborables(inicio_real, fin_real))
    periodos_rango = _generar_periodos_mensuales(inicio_real, fin_real)

    montos_periodo = [CERO for _ in periodos_rango]

    for act in prog:
        dias_act = cal.listar_dias_laborables(act.fecha_inicio, act.fecha_fin)
        if not dias_act or act.costo_total == CERO:
            continue
        total_dias_act = Decimal(len(dias_act))
        conteos: list[int] = []
        for _etiq, p_ini, p_fin in periodos_rango:
            conteos.append(sum(1 for d in dias_act if p_ini <= d <= p_fin))

        # Distribución proporcional exacta con ajuste del residuo en el último período activo
        ultimo_idx = max(i for i, c in enumerate(conteos) if c > 0)
        asignado = CERO
        for idx, cnt in enumerate(conteos):
            if cnt == 0:
                continue
            if idx == ultimo_idx:
                parte = redondear(act.costo_total - asignado, decimales_monto)
            else:
                parte = redondear(
                    act.costo_total * Decimal(cnt) / total_dias_act, decimales_monto
                )
                asignado += parte
            montos_periodo[idx] += parte

    monto_total = redondear(sum(montos_periodo, CERO), decimales_monto)
    periodos_calc: list[PeriodoValorado] = []
    acumulado = CERO

    for idx, (etiq, p_ini, p_fin) in enumerate(periodos_rango, start=1):
        monto_p = redondear(montos_periodo[idx - 1], decimales_monto)
        acumulado = redondear(acumulado + monto_p, decimales_monto)
        pct_p = (
            redondear((monto_p / monto_total) * CIEN, 4) if monto_total > CERO else CERO
        )
        pct_acum = (
            redondear((acumulado / monto_total) * CIEN, 4) if monto_total > CERO else CERO
        )
        periodos_calc.append(
            PeriodoValorado(
                numero_periodo=idx,
                etiqueta=etiq,
                fecha_inicio=p_ini,
                fecha_fin=p_fin,
                monto_parcial=monto_p,
                porcentaje_parcial=pct_p,
                monto_acumulado=acumulado,
                porcentaje_acumulado=pct_acum,
            )
        )

    ruta_critica = [
        actividad.codigo
        for actividad in sorted(
            (a for a in prog if a.es_critica), key=lambda a: (a.fecha_inicio, a.codigo)
        )
    ]

    return ResultadoCronograma(
        fecha_inicio_proyecto=inicio_real,
        fecha_fin_proyecto=fin_real,
        duracion_total_laborable=duracion_total,
        actividades=prog,
        periodos=periodos_calc,
        monto_total_programado=monto_total,
        ruta_critica=ruta_critica,
    )


@dataclass(frozen=True)
class UsoRecursoPeriodo:
    """Cantidad y costo de un recurso requerido en un período del cronograma."""

    periodo: str
    grupo: str
    codigo_recurso: str
    descripcion: str
    unidad: str
    cantidad: Decimal
    costo: Decimal


def calcular_uso_recursos_por_periodo(
    cronograma: ResultadoCronograma,
    recursos_por_actividad: dict[str, list[tuple[str, str, str, str, Decimal, Decimal]]],
    calendario: CalendarioLaboral | None = None,
    decimales_cantidad: int = 4,
    decimales_costo: int = 2,
) -> list[UsoRecursoPeriodo]:
    """Distribuye el consumo de recursos (cantidad y costo) de cada actividad por período.

    ``recursos_por_actividad`` mapea ``codigo_actividad`` a una lista de tuplas:
    ``(grupo, codigo_recurso, descripcion, unidad, cantidad_total_actividad, costo_total_actividad)``.
    """
    cal = calendario or CalendarioLaboral()
    acumulado: dict[tuple[str, str, str], dict[str, object]] = {}

    for act in cronograma.actividades:
        insumos = recursos_por_actividad.get(act.codigo, [])
        if not insumos:
            continue
        dias_act = cal.listar_dias_laborables(act.fecha_inicio, act.fecha_fin)
        if not dias_act:
            continue
        total_dias = Decimal(len(dias_act))

        # Fracciones por período con el residuo asignado al último período activo,
        # de modo que la suma de fracciones de cada actividad sea exactamente 1.
        conteos = [
            sum(1 for dia in dias_act if per.fecha_inicio <= dia <= per.fecha_fin)
            for per in cronograma.periodos
        ]
        indices_activos = [indice for indice, conteo in enumerate(conteos) if conteo > 0]
        if not indices_activos:
            continue
        ultimo_activo = indices_activos[-1]
        fraccion_asignada = CERO

        for indice, per in enumerate(cronograma.periodos):
            conteo = conteos[indice]
            if conteo == 0:
                continue
            if indice == ultimo_activo:
                fraccion = UNO - fraccion_asignada
            else:
                fraccion = Decimal(conteo) / total_dias
                fraccion_asignada += fraccion

            for grupo, cod_rec, desc_rec, und_rec, cant_tot, costo_tot in insumos:
                clave = (per.etiqueta, grupo, cod_rec)
                if clave not in acumulado:
                    acumulado[clave] = {
                        "descripcion": desc_rec,
                        "unidad": und_rec,
                        "cantidad": CERO,
                        "costo": CERO,
                    }
                acumulado[clave]["cantidad"] = acumulado[clave]["cantidad"] + (  # type: ignore[operator]
                    cant_tot * fraccion
                )
                acumulado[clave]["costo"] = acumulado[clave]["costo"] + (  # type: ignore[operator]
                    costo_tot * fraccion
                )

    # Cuadre exacto por recurso: la última celda de cada recurso absorbe el
    # residuo de redondeo, igual que hace el cronograma valorado.
    por_recurso: dict[tuple[str, str], list[tuple[str, dict[str, object]]]] = {}
    for (periodo, grupo, codigo), datos in acumulado.items():
        por_recurso.setdefault((grupo, codigo), []).append((periodo, datos))

    resultado: list[UsoRecursoPeriodo] = []
    for (grupo, codigo), filas in sorted(por_recurso.items()):
        filas.sort(key=lambda par: par[0])
        total_cantidad = sum((fila[1]["cantidad"] for fila in filas), CERO)  # type: ignore[arg-type]
        total_costo = sum((fila[1]["costo"] for fila in filas), CERO)  # type: ignore[arg-type]
        cantidad_asignada = CERO
        costo_asignado = CERO
        for indice, (periodo, datos) in enumerate(filas):
            if indice == len(filas) - 1:
                cantidad = redondear(total_cantidad - cantidad_asignada, decimales_cantidad)
                costo = redondear(total_costo - costo_asignado, decimales_costo)
            else:
                cantidad = redondear(datos["cantidad"], decimales_cantidad)  # type: ignore[arg-type]
                costo = redondear(datos["costo"], decimales_costo)  # type: ignore[arg-type]
            cantidad_asignada += cantidad
            costo_asignado += costo
            resultado.append(
                UsoRecursoPeriodo(
                    periodo=periodo,
                    grupo=grupo,
                    codigo_recurso=codigo,
                    descripcion=str(datos["descripcion"]),
                    unidad=str(datos["unidad"]),
                    cantidad=cantidad,
                    costo=costo,
                )
            )

    resultado.sort(key=lambda fila: (fila.periodo, fila.grupo, fila.codigo_recurso))
    return resultado
