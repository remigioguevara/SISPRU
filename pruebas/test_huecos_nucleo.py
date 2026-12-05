"""Pruebas de huecos identificados en el análisis (PC-07).

Cubren ramas que no tenían prueba: subanálisis recursivo, reajuste del anticipo
con renuncia, mora por causa de entidad y desglose con rubros sin APU.

Todos los datos son sintéticos: no se usa ninguna base ni archivo externo.
"""

from __future__ import annotations

from decimal import Decimal

import pytest

from src.nucleo.apu import (
    DefinicionApu,
    LineaApuEntrada,
    calcular_apu,
    resolver_apu_con_subanalisis,
)
from src.nucleo.presupuesto import (
    CapituloEntrada,
    ItemPresupuestoEntrada,
    calcular_desglose_recursos,
)
from src.nucleo.reajuste import (
    TerminoReajusteEntrada,
    calcular_reajuste_anticipo,
    evaluar_reajuste_con_mora,
)


def _linea(codigo: str, grupo: str, cantidad: str, tarifa: str) -> LineaApuEntrada:
    return LineaApuEntrada(
        codigo_recurso=codigo,
        descripcion=codigo,
        unidad="u",
        grupo=grupo,  # type: ignore[arg-type]
        cantidad=Decimal(cantidad),
        tarifa=Decimal(tarifa),
    )


# --------------------------------------------------------------------------
# 1. Subanálisis recursivo
# --------------------------------------------------------------------------


def test_subanalisis_resuelve_el_costo_del_apu_interno() -> None:
    """El componente SUB toma como tarifa el costo directo del APU referenciado."""
    catalogo = {
        "BASE": DefinicionApu(
            codigo="BASE",
            descripcion="APU base",
            unidad="u",
            componentes=[_linea("MAT-1", "MAT", "2", "8.5")],
        ),
        "COMP": DefinicionApu(
            codigo="COMP",
            descripcion="APU compuesto",
            unidad="u",
            componentes=[
                LineaApuEntrada(
                    codigo_recurso="BASE",
                    descripcion="",
                    unidad="",
                    grupo="SUB",
                    cantidad=Decimal("1"),
                    tarifa=Decimal("0"),
                ),
                _linea("MO-1", "MO", "1", "10"),
            ],
        ),
    }

    resultado = resolver_apu_con_subanalisis(
        "COMP", catalogo, porcentaje_indirectos=Decimal("20")
    )

    # BASE cuesta 2 × 8.5 = 17; COMP suma 17 (SUB) + 10 (MO) = 27.
    assert resultado.costo_directo == Decimal("27.0000")
    assert resultado.precio_unitario == Decimal("32.40")
    linea_sub = next(linea for linea in resultado.lineas if linea.grupo == "SUB")
    assert linea_sub.tarifa == Decimal("17.0000")


def test_subanalisis_detecta_ciclo() -> None:
    """A → B → A debe rechazarse con error explícito, no colgarse."""
    catalogo = {
        "A": DefinicionApu(
            "A",
            "APU A",
            "u",
            [
                LineaApuEntrada(
                    "B", "", "", "SUB", Decimal("1"), Decimal("0")
                )
            ],
        ),
        "B": DefinicionApu(
            "B",
            "APU B",
            "u",
            [
                LineaApuEntrada(
                    "A", "", "", "SUB", Decimal("1"), Decimal("0")
                )
            ],
        ),
    }

    with pytest.raises(ValueError, match="circular"):
        resolver_apu_con_subanalisis("A", catalogo)


def test_subanalisis_inexistente() -> None:
    """Un código ausente del catálogo produce KeyError."""
    with pytest.raises(KeyError):
        resolver_apu_con_subanalisis("NO-EXISTE", {})


# --------------------------------------------------------------------------
# 2. Reajuste del anticipo y renuncia
# --------------------------------------------------------------------------


def _terminos_al_10_por_ciento() -> list[TerminoReajusteEntrada]:
    return [
        TerminoReajusteEntrada(
            termino="B",
            coeficiente=Decimal("1.000"),
            indice_base=Decimal("100"),
            indice_actual=Decimal("110"),
        )
    ]


def test_reajuste_de_anticipo_normal() -> None:
    """El anticipo se reajusta con su propia fórmula."""
    resultado = calcular_reajuste_anticipo(
        Decimal("1000"), _terminos_al_10_por_ciento()
    )
    assert resultado.factor_reajuste == Decimal("1.100000")
    assert resultado.valor_reajustado == Decimal("1100.00")
    assert resultado.monto_reajuste == Decimal("100.00")


def test_reajuste_de_anticipo_con_renuncia() -> None:
    """Con renuncia no se aplica reajuste: factor 1 y monto cero."""
    resultado = calcular_reajuste_anticipo(
        Decimal("1000"), _terminos_al_10_por_ciento(), renuncia_reajuste=True
    )
    assert resultado.factor_reajuste == Decimal("1")
    assert resultado.valor_reajustado == Decimal("1000.00")
    assert resultado.monto_reajuste == Decimal("0.00")
    assert resultado.detalle_terminos == {}


def test_reajuste_de_anticipo_negativo_se_rechaza() -> None:
    """Un anticipo negativo no tiene sentido legal ni aritmético."""
    with pytest.raises(ValueError):
        calcular_reajuste_anticipo(Decimal("-1"), _terminos_al_10_por_ciento())


# --------------------------------------------------------------------------
# 3. Mora: causa de entidad y cumplimiento normal
# --------------------------------------------------------------------------


def _terminos(indice_actual: str) -> list[TerminoReajusteEntrada]:
    return [
        TerminoReajusteEntrada(
            termino="B",
            coeficiente=Decimal("1.000"),
            indice_base=Decimal("100"),
            indice_actual=Decimal(indice_actual),
        )
    ]


def test_mora_de_la_entidad_usa_indices_del_pago() -> None:
    """La mora de la entidad se reajusta con los índices del mes de pago."""
    resultado = evaluar_reajuste_con_mora(
        valor_programado_periodo=Decimal("1000"),
        valor_ejecutado_periodo=Decimal("800"),
        valor_base_p0=Decimal("1000"),
        terminos_periodo_programado=_terminos("100"),
        terminos_periodo_ejecucion=_terminos("110"),
        causa_retraso="MORA_ENTIDAD",
    )
    assert resultado.reajuste.factor_reajuste == Decimal("1.100000")
    assert "PAGO_EFECTIVO" in resultado.regimen_aplicado
    assert resultado.brecha_cumplimiento == Decimal("-200.00")


def test_cumplimiento_normal_usa_indices_del_periodo() -> None:
    """Sin causa de retraso, se aplican los índices del período de ejecución."""
    resultado = evaluar_reajuste_con_mora(
        valor_programado_periodo=Decimal("1000"),
        valor_ejecutado_periodo=Decimal("1000"),
        valor_base_p0=Decimal("1000"),
        terminos_periodo_programado=_terminos("100"),
        terminos_periodo_ejecucion=_terminos("110"),
        causa_retraso="NINGUNA",
    )
    assert resultado.reajuste.factor_reajuste == Decimal("1.100000")
    assert "PERIODO_NORMAL" in resultado.regimen_aplicado
    assert resultado.brecha_cumplimiento == Decimal("0.00")


def test_retraso_imputable_usa_indices_del_cronograma() -> None:
    """La mora imputable al contratista congela los índices del cronograma."""
    resultado = evaluar_reajuste_con_mora(
        valor_programado_periodo=Decimal("1000"),
        valor_ejecutado_periodo=Decimal("500"),
        valor_base_p0=Decimal("1000"),
        terminos_periodo_programado=_terminos("100"),
        terminos_periodo_ejecucion=_terminos("110"),
        causa_retraso="IMPUTABLE_CONTRATISTA",
    )
    assert resultado.reajuste.factor_reajuste == Decimal("1")
    assert "CRONOGRAMA_VIGENTE" in resultado.regimen_aplicado


# --------------------------------------------------------------------------
# 4. Desglose con rubros sin APU
# --------------------------------------------------------------------------


def test_desglose_omite_rubros_sin_apu() -> None:
    """Un rubro sin APU no aporta recursos, pero no rompe el desglose."""
    apu = calcular_apu(
        "APU-1",
        "Rubro con APU",
        "u",
        [_linea("MAT-1", "MAT", "3", "10")],
    )
    capitulos = [
        CapituloEntrada(
            codigo="01",
            descripcion="OBRA",
            items=[
                ItemPresupuestoEntrada(
                    "CON-APU",
                    "1.1",
                    "Con APU",
                    "u",
                    Decimal("2"),
                    Decimal("30"),
                    apu=apu,
                ),
                ItemPresupuestoEntrada(
                    "SIN-APU",
                    "1.2",
                    "Sin APU",
                    "u",
                    Decimal("5"),
                    Decimal("100"),
                ),
                ItemPresupuestoEntrada(
                    "CANTIDAD-CERO",
                    "1.3",
                    "Cantidad cero",
                    "u",
                    Decimal("0"),
                    Decimal("50"),
                    apu=apu,
                ),
            ],
        )
    ]

    desglose = calcular_desglose_recursos(capitulos)

    assert len(desglose) == 1
    recurso = desglose[0]
    assert recurso.codigo_recurso == "MAT-1"
    # 3 unidades por unidad de obra × 2 de cantidad = 6
    assert recurso.cantidad_total == Decimal("6.0000")
    assert recurso.costo_total == Decimal("60.00")
    assert recurso.incidencia_porcentual == Decimal("100.0000")
