"""Pruebas de persistencia de planillas (fase F4)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import ItemPlanilla, Planilla
from src.datos.repositorios import (
    cargar_planilla_de_bd,
    guardar_planilla_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada


def _proyecto_con_rubros(motor) -> int:
    proyecto_id = guardar_proyecto(
        motor,
        identificador="OBRA-PLANILLA",
        nombre="Proyecto planilla",
        ubicacion="Azuay",
        contratista="Constructora",
    )
    guardar_presupuesto_en_bd(
        motor,
        [
            CapituloEntrada(
                codigo="01",
                descripcion="OBRA",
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
        Decimal("20"),
        proyecto_id=proyecto_id,
    )
    return proyecto_id


def test_guardar_y_cargar_planilla(tmp_path: Path) -> None:
    """La planilla guardada debe recuperarse con ítems y descuentos."""
    motor = inicializar_base_datos(tmp_path / "planilla.sqlite")
    try:
        proyecto_id = _proyecto_con_rubros(motor)
        planilla_id = guardar_planilla_en_bd(
            motor,
            1,
            [("RUB-1", Decimal("4"), Decimal("112.575")), ("RUB-2", Decimal("2"), Decimal("12"))],
            proyecto_id=proyecto_id,
            descripcion="Planilla 1",
            porcentaje_anticipo=Decimal("30"),
            estado_reajuste="PROVISIONAL",
            valor_ejecutado=Decimal("474.30"),
            valor_reajuste=Decimal("18.40"),
            valor_base_p0=Decimal("332.01"),
            descuentos=[("Anticipo", Decimal("10"), Decimal("45"))],
        )
        assert planilla_id > 0

        cargada = cargar_planilla_de_bd(motor, numero=1, proyecto_id=proyecto_id)
        assert cargada is not None
        assert cargada.descripcion == "Planilla 1"
        assert cargada.porcentaje_anticipo == Decimal("30.000000")
        assert cargada.valor_reajuste == Decimal("18.400000")
        assert [item[0] for item in cargada.items] == ["RUB-1", "RUB-2"]
        assert cargada.items[0][2] == Decimal("4.000000")
        assert cargada.items[0][3] == Decimal("112.575000")
        assert cargada.descuentos == [("Anticipo", Decimal("10.000000"), Decimal("45.000000"))]
    finally:
        motor.dispose()


def test_guardar_dos_veces_no_duplica_y_conserva_id(tmp_path: Path) -> None:
    """Sincronizar por diferencia mantiene el id y no duplica ítems."""
    motor = inicializar_base_datos(tmp_path / "planilla_repetida.sqlite")
    try:
        proyecto_id = _proyecto_con_rubros(motor)
        primero = guardar_planilla_en_bd(
            motor,
            1,
            [("RUB-1", Decimal("4"), Decimal("112.575")), ("RUB-2", Decimal("2"), Decimal("12"))],
            proyecto_id=proyecto_id,
        )
        segundo = guardar_planilla_en_bd(
            motor,
            1,
            [("RUB-1", Decimal("6"), Decimal("112.575")), ("RUB-2", Decimal("2"), Decimal("12"))],
            proyecto_id=proyecto_id,
        )
        assert primero == segundo

        with abrir_sesion(motor) as sesion:
            assert sesion.scalar(select(func.count()).select_from(Planilla)) == 1
            assert sesion.scalar(select(func.count()).select_from(ItemPlanilla)) == 2

        cargada = cargar_planilla_de_bd(motor, proyecto_id=proyecto_id)
        assert cargada is not None
        assert cargada.items[0][2] == Decimal("6.000000")
    finally:
        motor.dispose()


def test_retirar_un_rubro_lo_elimina_de_la_planilla(tmp_path: Path) -> None:
    """Un rubro que ya no figura en la entrada desaparece de la planilla."""
    motor = inicializar_base_datos(tmp_path / "planilla_retiro.sqlite")
    try:
        proyecto_id = _proyecto_con_rubros(motor)
        guardar_planilla_en_bd(
            motor,
            1,
            [("RUB-1", Decimal("4"), Decimal("112.575")), ("RUB-2", Decimal("2"), Decimal("12"))],
            proyecto_id=proyecto_id,
        )
        guardar_planilla_en_bd(
            motor, 1, [("RUB-1", Decimal("4"), Decimal("112.575"))], proyecto_id=proyecto_id
        )

        cargada = cargar_planilla_de_bd(motor, proyecto_id=proyecto_id)
        assert cargada is not None
        assert [item[0] for item in cargada.items] == ["RUB-1"]
    finally:
        motor.dispose()


def test_rubro_inexistente_se_reporta_y_se_omite(tmp_path: Path) -> None:
    """Un código que no está en el presupuesto no debe romper el guardado."""
    motor = inicializar_base_datos(tmp_path / "planilla_desconocido.sqlite")
    try:
        proyecto_id = _proyecto_con_rubros(motor)
        advertencias: list[str] = []
        guardar_planilla_en_bd(
            motor,
            1,
            [("RUB-1", Decimal("4"), Decimal("112.575")), ("NO-EXISTE", Decimal("1"), Decimal("1"))],
            proyecto_id=proyecto_id,
            advertencias=advertencias,
        )
        assert advertencias and "NO-EXISTE" in advertencias[0]
        cargada = cargar_planilla_de_bd(motor, proyecto_id=proyecto_id)
        assert cargada is not None
        assert [item[0] for item in cargada.items] == ["RUB-1"]
    finally:
        motor.dispose()


def test_interfaz_guarda_y_recarga_la_planilla(qtbot, tmp_path: Path) -> None:
    """Ctrl+S persiste la planilla y una ventana nueva la recupera."""
    motor = inicializar_base_datos(tmp_path / "planilla_ui.sqlite")
    try:
        primera = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(primera)
        primera.aceptar_datos_de_ejemplo()

        tabla = primera.mod_reajuste.tabla_planilla
        filas_antes = tabla.rowCount()
        assert filas_antes > 0
        codigo_primero = tabla.item(0, 0).text()
        cantidad_primera = tabla.item(0, 2).text()

        primera.guardar_todo_en_bd()

        segunda = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(segunda)
        tabla_nueva = segunda.mod_reajuste.tabla_planilla
        assert tabla_nueva.rowCount() == filas_antes
        assert tabla_nueva.item(0, 0).text() == codigo_primero
        assert tabla_nueva.item(0, 2).text() == cantidad_primera
    finally:
        motor.dispose()
