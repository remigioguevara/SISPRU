"""Pruebas de la clonación completa de proyectos (tarea C7).

Verifican que el clon incluya cronograma, fórmula, planillas y campos
normativos, no solo el presupuesto.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import (
    ActividadCronograma,
    Cronograma,
    DescuentoPlanilla,
    DiaNoLaborable,
    EnlaceActividad,
    FormulaPolinomica,
    ItemPlanilla,
    ItemPresupuesto,
    Planilla,
    Proyecto,
)
from src.datos.repositorios import (
    duplicar_proyecto,
    guardar_cronograma_en_bd,
    guardar_formula_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.cronograma import ActividadEntrada, EnlaceEntrada
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada
from src.nucleo.reajuste import TerminoFormulaEntrada


def _preparar_proyecto_completo(motor) -> int:
    proyecto_id = guardar_proyecto(
        motor,
        identificador="OBRA-ORIGEN",
        nombre="Proyecto origen",
        ubicacion="Azuay",
        contratista="Constructora",
        porcentaje_indirectos=Decimal("18.5"),
    )
    with abrir_sesion(motor) as sesion:
        proyecto = sesion.get(Proyecto, proyecto_id)
        assert proyecto is not None
        proyecto.codigo_cpc = "CPC-01"
        proyecto.regimen = "OBRA_PUBLICA"
        proyecto.tipo_procedimiento = "LICITACION_OBRA"
        proyecto.fecha_base_b0 = date(2026, 1, 1)
        proyecto.porcentaje_vae_meta = Decimal("5.5")
        proyecto.renuncia_reajuste = True

    guardar_presupuesto_en_bd(
        motor,
        [
            CapituloEntrada(
                codigo="01",
                descripcion="OBRA CIVIL",
                items=[
                    ItemPresupuestoEntrada(
                        "RUB-1", "1.1", "Rubro uno", "m3", Decimal("10"), Decimal("95")
                    ),
                    ItemPresupuestoEntrada(
                        "RUB-2", "1.2", "Rubro dos", "m2", Decimal("5"), Decimal("10")
                    ),
                ],
            )
        ],
        Decimal("18.5"),
        proyecto_id=proyecto_id,
    )
    guardar_cronograma_en_bd(
        motor,
        date(2026, 1, 5),
        [
            ActividadEntrada("RUB-1", "Rubro uno", 10, Decimal("950")),
            ActividadEntrada("RUB-2", "Rubro dos", 5, Decimal("50")),
        ],
        proyecto_id=proyecto_id,
        enlaces=[EnlaceEntrada("RUB-1", "RUB-2", tipo="FS", posposicion_dias=2)],
    )
    guardar_formula_en_bd(
        motor,
        [
            TerminoFormulaEntrada("B", "Mano de obra", Decimal("300")),
            TerminoFormulaEntrada("X", "Varios", Decimal("100")),
        ],
        [Decimal("0.750"), Decimal("0.250")],
        proyecto_id=proyecto_id,
    )

    with abrir_sesion(motor) as sesion:
        id_rubro = sesion.scalar(
            select(ItemPresupuesto.id).where(ItemPresupuesto.codigo == "RUB-1")
        )
        assert id_rubro is not None
        cronograma = sesion.scalar(
            select(Cronograma).where(Cronograma.proyecto_id == proyecto_id)
        )
        assert cronograma is not None
        sesion.add(
            DiaNoLaborable(cronograma_id=cronograma.id, fecha=date(2026, 5, 24), motivo="Feriado")
        )
        planilla = Planilla(proyecto_id=proyecto_id, numero=1, descripcion="Planilla 1")
        sesion.add(planilla)
        sesion.flush()
        sesion.add(
            ItemPlanilla(
                planilla_id=planilla.id,
                item_presupuesto_id=id_rubro,
                cantidad_ejecutada=Decimal("4"),
                precio_unitario=Decimal("112.575"),
            )
        )
        sesion.add(
            DescuentoPlanilla(
                planilla_id=planilla.id,
                descripcion="Anticipo",
                porcentaje=Decimal("10"),
                monto=Decimal("45"),
            )
        )
    return proyecto_id


def test_duplicar_proyecto_copia_todo_el_contenido(tmp_path: Path) -> None:
    """El clon debe incluir cronograma, fórmula, planillas y campos normativos."""
    motor = inicializar_base_datos(tmp_path / "duplicar.sqlite")
    try:
        origen_id = _preparar_proyecto_completo(motor)
        clon_id = duplicar_proyecto(motor, origen_id, "OBRA-CLON", "Proyecto clonado")
        assert clon_id != origen_id

        with abrir_sesion(motor) as sesion:
            clon = sesion.get(Proyecto, clon_id)
            assert clon is not None
            assert clon.identificador == "OBRA-CLON"
            assert clon.codigo_cpc == "CPC-01"
            assert clon.regimen == "OBRA_PUBLICA"
            assert clon.tipo_procedimiento == "LICITACION_OBRA"
            assert clon.fecha_base_b0 == date(2026, 1, 1)
            assert clon.porcentaje_vae_meta == Decimal("5.500000")
            assert clon.renuncia_reajuste is True

            assert sesion.scalar(
                select(func.count())
                .select_from(ItemPresupuesto)
                .where(ItemPresupuesto.proyecto_id == clon_id)
            ) == 2
            assert sesion.scalar(
                select(func.count())
                .select_from(FormulaPolinomica)
                .where(FormulaPolinomica.proyecto_id == clon_id)
            ) == 2
            assert sesion.scalar(
                select(func.count())
                .select_from(Cronograma)
                .where(Cronograma.proyecto_id == clon_id)
            ) == 1

            cronograma_clon = sesion.scalar(
                select(Cronograma).where(Cronograma.proyecto_id == clon_id)
            )
            assert cronograma_clon is not None
            actividades = sesion.scalar(
                select(func.count())
                .select_from(ActividadCronograma)
                .where(ActividadCronograma.cronograma_id == cronograma_clon.id)
            )
            assert actividades == 2
            ids_actividades_clon = list(
                sesion.scalars(
                    select(ActividadCronograma.id).where(
                        ActividadCronograma.cronograma_id == cronograma_clon.id
                    )
                ).all()
            )
            enlaces_clon = sesion.scalars(
                select(EnlaceActividad).where(
                    EnlaceActividad.predecesora_id.in_(ids_actividades_clon)
                )
            ).all()
            assert len(enlaces_clon) == 1
            assert enlaces_clon[0].posposicion_dias == 2
            assert sesion.scalar(
                select(func.count())
                .select_from(DiaNoLaborable)
                .where(DiaNoLaborable.cronograma_id == cronograma_clon.id)
            ) == 1

            planilla_clon = sesion.scalar(
                select(Planilla).where(Planilla.proyecto_id == clon_id)
            )
            assert planilla_clon is not None
            assert sesion.scalar(
                select(func.count())
                .select_from(ItemPlanilla)
                .where(ItemPlanilla.planilla_id == planilla_clon.id)
            ) == 1
            assert sesion.scalar(
                select(func.count())
                .select_from(DescuentoPlanilla)
                .where(DescuentoPlanilla.planilla_id == planilla_clon.id)
            ) == 1

            # El ítem de planilla del clon debe apuntar a un rubro del clon.
            item_planilla = sesion.scalar(
                select(ItemPlanilla).where(ItemPlanilla.planilla_id == planilla_clon.id)
            )
            assert item_planilla is not None
            rubro = sesion.get(ItemPresupuesto, item_planilla.item_presupuesto_id)
            assert rubro is not None
            assert rubro.proyecto_id == clon_id
    finally:
        motor.dispose()
