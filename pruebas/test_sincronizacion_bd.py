"""Pruebas de la sincronización por diferencia de cronograma y fórmula polinómica.

Verifican que guardar dos veces conserve los identificadores (y con ellos los
enlaces y el avance) y que solo se elimine lo que realmente se retiró.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import (
    ActividadCronograma,
    EnlaceActividad,
    FormulaPolinomica,
)
from src.datos.repositorios import (
    cargar_cronograma_de_bd,
    cargar_formula_de_bd,
    guardar_cronograma_en_bd,
    guardar_formula_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.cronograma import ActividadEntrada, EnlaceEntrada
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada
from src.nucleo.reajuste import TerminoFormulaEntrada

FECHA_INICIO = date(2026, 1, 5)


def _proyecto(motor, identificador: str = "OBRA-SYNC") -> int:
    return guardar_proyecto(
        motor,
        identificador=identificador,
        nombre="Proyecto de sincronización",
        ubicacion="Azuay",
        contratista="Constructora de prueba",
        porcentaje_indirectos=Decimal("20"),
    )


def _presupuesto_base(motor, proyecto_id: int) -> None:
    guardar_presupuesto_en_bd(
        motor,
        [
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
        ],
        Decimal("20"),
        proyecto_id=proyecto_id,
    )


def _actividades(duracion_rubro_uno: int = 10) -> list[ActividadEntrada]:
    return [
        ActividadEntrada(
            codigo="RUB-1",
            descripcion="Rubro uno",
            duracion_dias=duracion_rubro_uno,
            costo_total=Decimal("950.00"),
        ),
        ActividadEntrada(
            codigo="RUB-2",
            descripcion="Rubro dos",
            duracion_dias=5,
            costo_total=Decimal("50.00"),
        ),
    ]


def _ids_actividades(motor, cronograma_id: int) -> dict[int, int]:
    with abrir_sesion(motor) as sesion:
        filas = sesion.execute(
            select(ActividadCronograma.item_presupuesto_id, ActividadCronograma.id).where(
                ActividadCronograma.cronograma_id == cronograma_id
            )
        ).all()
    return {item_id: actividad_id for item_id, actividad_id in filas}


def test_cronograma_conserva_identificadores_avance_y_enlaces(tmp_path: Path) -> None:
    """Un segundo guardado debe actualizar en sitio, no recrear actividades ni enlaces."""
    motor = inicializar_base_datos(tmp_path / "sync_cronograma.sqlite")
    try:
        proyecto_id = _proyecto(motor)
        _presupuesto_base(motor, proyecto_id)

        enlaces = [EnlaceEntrada("RUB-1", "RUB-2", tipo="FS")]
        cronograma_id = guardar_cronograma_en_bd(
            motor,
            FECHA_INICIO,
            _actividades(),
            proyecto_id=proyecto_id,
            enlaces=enlaces,
        )
        ids_previos = _ids_actividades(motor, cronograma_id)
        assert len(ids_previos) == 2

        with abrir_sesion(motor) as sesion:
            id_enlace = sesion.scalar(select(EnlaceActividad.id))
        assert id_enlace is not None

        ids_items = sorted(ids_previos)
        with abrir_sesion(motor) as sesion:
            primera = sesion.get(ActividadCronograma, ids_previos[ids_items[0]])
            assert primera is not None
            primera.porcentaje_desarrollo = Decimal("40")

        cronograma_id_2 = guardar_cronograma_en_bd(
            motor,
            date(2026, 2, 2),
            _actividades(20),
            proyecto_id=proyecto_id,
            enlaces=enlaces,
        )

        assert cronograma_id_2 == cronograma_id
        assert _ids_actividades(motor, cronograma_id) == ids_previos

        with abrir_sesion(motor) as sesion:
            conservada = sesion.get(ActividadCronograma, ids_previos[ids_items[0]])
            assert conservada is not None
            assert conservada.duracion_dias == 20
            assert conservada.porcentaje_desarrollo == Decimal("40")
            assert sesion.scalar(select(func.count()).select_from(EnlaceActividad)) == 1
            assert sesion.scalar(select(EnlaceActividad.id)) == id_enlace
    finally:
        motor.dispose()


def test_cronograma_elimina_solo_actividades_retiradas(tmp_path: Path) -> None:
    """Quitar una actividad del cronograma no debe tocar las demás."""
    motor = inicializar_base_datos(tmp_path / "sync_cronograma_retiro.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-2")
        _presupuesto_base(motor, proyecto_id)

        cronograma_id = guardar_cronograma_en_bd(
            motor, FECHA_INICIO, _actividades(), proyecto_id=proyecto_id
        )
        ids_previos = _ids_actividades(motor, cronograma_id)

        solo_uno = [_actividades()[0]]
        guardar_cronograma_en_bd(motor, FECHA_INICIO, solo_uno, proyecto_id=proyecto_id)

        restantes = _ids_actividades(motor, cronograma_id)
        assert len(restantes) == 1
        assert set(restantes) & set(ids_previos)
    finally:
        motor.dispose()


def test_cronograma_rechaza_duracion_no_positiva(tmp_path: Path) -> None:
    """Una duración de cero o negativa debe rechazarse con ValueError."""
    motor = inicializar_base_datos(tmp_path / "sync_cronograma_invalido.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-3")
        invalida = [
            ActividadEntrada(
                codigo="RUB-1",
                descripcion="Rubro uno",
                duracion_dias=0,
                costo_total=Decimal("950.00"),
            )
        ]
        with pytest.raises(ValueError):
            guardar_cronograma_en_bd(motor, FECHA_INICIO, invalida, proyecto_id=proyecto_id)
    finally:
        motor.dispose()


def test_cargar_cronograma_devuelve_actividades_y_enlaces(tmp_path: Path) -> None:
    """La carga debe devolver lo mismo que se guardó, incluidos los enlaces."""
    motor = inicializar_base_datos(tmp_path / "carga_cronograma.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-CARGA")
        _presupuesto_base(motor, proyecto_id)
        guardar_cronograma_en_bd(
            motor,
            FECHA_INICIO,
            _actividades(),
            proyecto_id=proyecto_id,
            enlaces=[EnlaceEntrada("RUB-1", "RUB-2", tipo="FS", posposicion_dias=2)],
        )

        cargado = cargar_cronograma_de_bd(motor, proyecto_id=proyecto_id)
        assert cargado is not None
        fecha, actividades, enlaces = cargado
        assert fecha == FECHA_INICIO
        assert [a.codigo for a in actividades] == ["RUB-1", "RUB-2"]
        assert [a.duracion_dias for a in actividades] == [10, 5]
        assert len(enlaces) == 1
        assert enlaces[0].codigo_predecesora == "RUB-1"
        assert enlaces[0].codigo_sucesora == "RUB-2"
        assert enlaces[0].posposicion_dias == 2
    finally:
        motor.dispose()


def test_formula_conserva_terminos_y_actualiza_coeficientes(tmp_path: Path) -> None:
    """Los términos que permanecen conservan su id; solo desaparece el retirado."""
    motor = inicializar_base_datos(tmp_path / "sync_formula.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-4")

        terminos = [
            TerminoFormulaEntrada("B", "Mano de obra", Decimal("300")),
            TerminoFormulaEntrada("C", "Materiales", Decimal("500")),
            TerminoFormulaEntrada("D", "Equipo", Decimal("200")),
        ]
        guardar_formula_en_bd(
            motor,
            terminos,
            [Decimal("0.300"), Decimal("0.500"), Decimal("0.200")],
            proyecto_id=proyecto_id,
        )
        with abrir_sesion(motor) as sesion:
            ids_previos = {
                fila.termino: fila.id
                for fila in sesion.scalars(
                    select(FormulaPolinomica).where(
                        FormulaPolinomica.proyecto_id == proyecto_id
                    )
                )
            }
        assert set(ids_previos) == {"B", "C", "D"}

        guardar_formula_en_bd(
            motor,
            terminos[:2],
            [Decimal("0.250"), Decimal("0.750")],
            proyecto_id=proyecto_id,
        )

        with abrir_sesion(motor) as sesion:
            filas = sesion.scalars(
                select(FormulaPolinomica).where(FormulaPolinomica.proyecto_id == proyecto_id)
            ).all()
            por_termino = {fila.termino: fila for fila in filas}
        assert set(por_termino) == {"B", "C"}
        assert por_termino["B"].id == ids_previos["B"]
        assert por_termino["C"].id == ids_previos["C"]
        assert por_termino["B"].coeficiente == Decimal("0.250000")
        assert por_termino["C"].coeficiente == Decimal("0.750000")
        assert por_termino["B"].costo_directo == Decimal("300.000000")
    finally:
        motor.dispose()


def test_cargar_formula_devuelve_terminos_y_coeficientes(tmp_path: Path) -> None:
    """La carga de la fórmula debe devolver términos, descripciones y coeficientes."""
    motor = inicializar_base_datos(tmp_path / "carga_formula.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-6")
        terminos = [
            TerminoFormulaEntrada("B", "Mano de obra", Decimal("300")),
            TerminoFormulaEntrada("X", "Varios", Decimal("100")),
        ]
        guardar_formula_en_bd(
            motor, terminos, [Decimal("0.750"), Decimal("0.250")], proyecto_id=proyecto_id
        )

        cargada = cargar_formula_de_bd(motor, proyecto_id=proyecto_id)
        assert cargada is not None
        terminos_cargados, coeficientes = cargada
        assert [t.termino for t in terminos_cargados] == ["B", "X"]
        assert [t.descripcion for t in terminos_cargados] == ["Mano de obra", "Varios"]
        assert coeficientes == [Decimal("0.750000"), Decimal("0.250000")]
    finally:
        motor.dispose()


def test_formula_rechaza_longitudes_incompatibles(tmp_path: Path) -> None:
    """Términos y coeficientes deben tener la misma cantidad."""
    motor = inicializar_base_datos(tmp_path / "sync_formula_invalida.sqlite")
    try:
        proyecto_id = _proyecto(motor, "OBRA-SYNC-5")
        terminos = [TerminoFormulaEntrada("B", "Mano de obra", Decimal("300"))]
        with pytest.raises(ValueError):
            guardar_formula_en_bd(
                motor, terminos, [Decimal("0.5"), Decimal("0.5")], proyecto_id=proyecto_id
            )
    finally:
        motor.dispose()
