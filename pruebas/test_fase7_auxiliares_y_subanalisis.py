"""Pruebas de la Fase 7: Subanálisis anidados y Cuadros Auxiliares interactivos."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import listar_recursos
from src.nucleo import DefinicionApu, LineaApuEntrada, resolver_apu_con_subanalisis


def test_subanalisis_anidados_y_deteccion_ciclos() -> None:
    """Resuelve un APU con subanálisis anidado y rechaza ciclos infinitos."""
    catalogo = {
        "SUB-MORT": DefinicionApu(
            codigo="SUB-MORT",
            descripcion="Mortero cemento-arena 1:4",
            unidad="m3",
            componentes=[
                LineaApuEntrada("MAT-CEM", "Cemento", "saco", "MAT", Decimal("8"), Decimal("8.00")),
                LineaApuEntrada("MAT-ARE", "Arena", "m3", "MAT", Decimal("1.1"), Decimal("20.00")),
            ],
        ),
        "MAMP-BLOQ": DefinicionApu(
            codigo="MAMP-BLOQ",
            descripcion="Mampostería de bloque 15 cm",
            unidad="m2",
            componentes=[
                LineaApuEntrada("MAT-BLQ", "Bloque 15 cm", "u", "MAT", Decimal("13"), Decimal("0.50")),
                LineaApuEntrada("SUB-MORT", "Mortero 1:4", "m3", "SUB", Decimal("0.05"), Decimal("0")),
            ],
        ),
    }
    # SUB-MORT CD = 64 + 22 = 86.00; MAMP-BLOQ = 6.50 + (0.05 * 86.00 = 4.30) = 10.80
    res = resolver_apu_con_subanalisis(
        "MAMP-BLOQ", catalogo, porcentaje_indirectos=Decimal("20")
    )
    assert res.subtotal_materiales == Decimal("6.5000")
    assert res.subtotal_subanalisis == Decimal("4.3000")
    assert res.costo_directo == Decimal("10.8000")
    assert res.precio_unitario == Decimal("12.96")

    # Ciclo A -> B -> A
    ciclico = {
        "A": DefinicionApu("A", "A", "u", [LineaApuEntrada("B", "B", "u", "SUB", Decimal("1"), Decimal("0"))]),
        "B": DefinicionApu("B", "B", "u", [LineaApuEntrada("A", "A", "u", "SUB", Decimal("1"), Decimal("0"))]),
    }
    with pytest.raises(ValueError, match="circular"):
        resolver_apu_con_subanalisis("A", ciclico)


def test_cuadros_auxiliares_ui_guardan_en_catalogo(qtbot, tmp_path: Path) -> None:
    """Valida los 3 cuadros auxiliares en Qt6 y su propagación automática a la Base de Precios."""
    motor = inicializar_base_datos(tmp_path / "ui_auxiliares.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        tarifa_eq = ventana.mod_auxiliares.guardar_equipo_en_catalogo()
        tarifa_mo = ventana.mod_auxiliares.guardar_mo_en_catalogo()
        tarifa_tr = ventana.mod_auxiliares.guardar_transporte_en_catalogo()

        assert tarifa_eq == Decimal("37.5000")
        assert tarifa_mo == Decimal("4.2500")
        assert tarifa_tr == Decimal("1.8750")

        recursos = listar_recursos(motor, ventana.mod_base_precios.base_activa_id)
        codigos = {r.codigo for r in recursos}
        assert {"EQ-VOLQ-8M3", "MO-ALB", "TR-ARIDOS-5KM"}.issubset(codigos)
        assert ventana.mod_base_precios.tabla_recursos.rowCount() >= 3
    finally:
        motor.dispose()
