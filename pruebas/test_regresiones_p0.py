"""Pruebas de regresión de los defectos P0 detectados en el análisis del 2026-12-05.

Cubren dos garantías que antes no estaban protegidas:

1. El precio unitario es el mismo en el APU y en el Presupuesto.
2. Guardar el presupuesto no destruye las actividades del cronograma.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import ActividadCronograma, Cronograma, ItemPresupuesto
from src.datos.repositorios import (
    cargar_presupuesto_de_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.apu import LineaApuEntrada, calcular_apu
from src.nucleo.presupuesto import (
    CapituloEntrada,
    ItemPresupuestoEntrada,
    calcular_presupuesto,
)


def _apu_de_un_recurso(costo_directo: Decimal, porcentaje: Decimal):
    """Construye un APU de una sola línea cuyo costo directo es el indicado."""
    linea = LineaApuEntrada(
        codigo_recurso="R-001",
        descripcion="Recurso de prueba",
        unidad="u",
        grupo="MAT",
        cantidad=Decimal("1"),
        tarifa=costo_directo,
    )
    return calcular_apu(
        "APU-REG", "Rubro de prueba", "u", [linea], porcentaje_indirectos=porcentaje
    )


@pytest.mark.parametrize(
    ("costo_directo", "porcentaje"),
    [
        ("1.37", "13.5"),
        ("70.00", "20"),
        ("1234.5678", "18.5"),
        ("0.01", "7.25"),
        ("95.00", "0"),
    ],
)
def test_precio_unitario_coincide_entre_apu_y_presupuesto(
    costo_directo: str, porcentaje: str
) -> None:
    """El APU y el Presupuesto deben producir exactamente el mismo precio unitario."""
    cd = Decimal(costo_directo)
    pct = Decimal(porcentaje)

    apu = _apu_de_un_recurso(cd, pct)
    item = ItemPresupuestoEntrada(
        codigo="R-001",
        item="1.1",
        descripcion="Rubro de prueba",
        unidad="u",
        cantidad=Decimal("1"),
        costo_directo_unitario=cd,
    )
    presupuesto = calcular_presupuesto(
        [CapituloEntrada(codigo="01", descripcion="Capítulo", items=[item])],
        porcentaje_indirectos=pct,
    )

    precio_presupuesto = presupuesto.capitulos[0].items[0].precio_unitario
    assert apu.precio_unitario == precio_presupuesto
    # La suma mostrada debe cuadrar: costo directo + indirectos = precio unitario.
    assert apu.costo_directo + apu.costo_indirecto == apu.precio_unitario


def _capitulos_regresion(cantidad_rubro_uno: str = "10") -> list[CapituloEntrada]:
    """Presupuesto de prueba con dos rubros."""
    return [
        CapituloEntrada(
            codigo="01",
            descripcion="OBRA CIVIL",
            items=[
                ItemPresupuestoEntrada(
                    codigo="RUB-1",
                    item="1.1",
                    descripcion="Rubro uno",
                    unidad="m3",
                    cantidad=Decimal(cantidad_rubro_uno),
                    costo_directo_unitario=Decimal("95.00"),
                ),
                ItemPresupuestoEntrada(
                    codigo="RUB-2",
                    item="1.2",
                    descripcion="Rubro dos",
                    unidad="m2",
                    cantidad=Decimal("5"),
                    costo_directo_unitario=Decimal("10.00"),
                ),
            ],
        )
    ]


def _crear_proyecto(motor) -> int:
    return guardar_proyecto(
        motor,
        identificador="OBRA-REG-2026",
        nombre="Proyecto de regresión",
        ubicacion="Azuay",
        contratista="Constructora de prueba",
        porcentaje_indirectos=Decimal("20"),
    )


def _programar_actividades(motor, proyecto_id: int) -> dict[str, int]:
    """Crea un cronograma con una actividad por rubro y devuelve {código: id actividad}."""
    ids: dict[str, int] = {}
    with abrir_sesion(motor) as sesion:
        cronograma = Cronograma(
            proyecto_id=proyecto_id,
            descripcion="Cronograma de regresión",
            fecha_inicio=date(2026, 1, 5),
            numero_periodos=2,
        )
        sesion.add(cronograma)
        sesion.flush()
        items = sesion.scalars(
            select(ItemPresupuesto).where(ItemPresupuesto.proyecto_id == proyecto_id)
        ).all()
        for item in items:
            actividad = ActividadCronograma(
                cronograma_id=cronograma.id,
                item_presupuesto_id=item.id,
                fecha_inicio=date(2026, 1, 5),
                duracion_dias=10,
            )
            sesion.add(actividad)
            sesion.flush()
            ids[item.codigo] = actividad.id
    return ids


def _contar(motor, modelo) -> int:
    with abrir_sesion(motor) as sesion:
        return sesion.scalar(select(func.count()).select_from(modelo)) or 0


def test_guardar_presupuesto_conserva_actividades_del_cronograma(tmp_path: Path) -> None:
    """Guardar dos veces el mismo presupuesto no debe borrar las actividades del cronograma."""
    motor = inicializar_base_datos(tmp_path / "regresion_cronograma.sqlite")
    try:
        proyecto_id = _crear_proyecto(motor)
        guardar_presupuesto_en_bd(
            motor, _capitulos_regresion(), Decimal("20"), proyecto_id=proyecto_id
        )

        with abrir_sesion(motor) as sesion:
            id_rubro_uno = sesion.scalar(
                select(ItemPresupuesto.id).where(ItemPresupuesto.codigo == "RUB-1")
            )
        actividades = _programar_actividades(motor, proyecto_id)
        assert len(actividades) == 2

        # Segundo guardado con la cantidad modificada: debe actualizar, no recrear.
        guardar_presupuesto_en_bd(
            motor, _capitulos_regresion("15"), Decimal("20"), proyecto_id=proyecto_id
        )

        assert _contar(motor, ItemPresupuesto) == 2
        assert _contar(motor, ActividadCronograma) == 2

        with abrir_sesion(motor) as sesion:
            rubro_uno = sesion.scalar(
                select(ItemPresupuesto).where(ItemPresupuesto.codigo == "RUB-1")
            )
            assert rubro_uno is not None
            assert rubro_uno.id == id_rubro_uno
            assert rubro_uno.cantidad == Decimal("15.000000")

        cargado = cargar_presupuesto_de_bd(motor, proyecto_id=proyecto_id)
        assert cargado is not None
        capitulos, indirectos = cargado
        assert indirectos == Decimal("20.000000")
        codigos = {item.codigo for item in capitulos[0].items}
        assert codigos == {"RUB-1", "RUB-2"}
    finally:
        motor.dispose()


def test_guardar_presupuesto_elimina_solo_los_rubros_retirados(tmp_path: Path) -> None:
    """Al quitar un rubro se borra su actividad, pero no la de los rubros que siguen."""
    motor = inicializar_base_datos(tmp_path / "regresion_retiro.sqlite")
    try:
        proyecto_id = _crear_proyecto(motor)
        guardar_presupuesto_en_bd(
            motor, _capitulos_regresion(), Decimal("20"), proyecto_id=proyecto_id
        )
        _programar_actividades(motor, proyecto_id)
        assert _contar(motor, ActividadCronograma) == 2

        solo_uno = [
            CapituloEntrada(
                codigo="01",
                descripcion="OBRA CIVIL",
                items=[
                    ItemPresupuestoEntrada(
                        codigo="RUB-1",
                        item="1.1",
                        descripcion="Rubro uno",
                        unidad="m3",
                        cantidad=Decimal("10"),
                        costo_directo_unitario=Decimal("95.00"),
                    )
                ],
            )
        ]
        guardar_presupuesto_en_bd(motor, solo_uno, Decimal("20"), proyecto_id=proyecto_id)

        assert _contar(motor, ItemPresupuesto) == 1
        assert _contar(motor, ActividadCronograma) == 1

        with abrir_sesion(motor) as sesion:
            codigo_vivo = sesion.scalar(
                select(ItemPresupuesto.codigo).where(ItemPresupuesto.proyecto_id == proyecto_id)
            )
        assert codigo_vivo == "RUB-1"
    finally:
        motor.dispose()
