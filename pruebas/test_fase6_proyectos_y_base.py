"""Pruebas de la Fase 6: Gestor Multi-Proyecto, Base de Precios Maestra, Recálculo y Unión."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import (
    cargar_presupuesto_de_bd,
    crear_base_precios,
    duplicar_proyecto,
    guardar_apu_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
    guardar_recurso,
    listar_apus,
    listar_proyectos,
    listar_recursos,
    obtener_o_crear_base_default,
    recalcular_base_precios,
    unir_bases_precios,
)
from src.nucleo import (
    CapituloEntrada,
    ItemPresupuestoEntrada,
    LineaApuEntrada,
    calcular_apu,
)


def test_multi_proyecto_y_duplicacion_completa(tmp_path: Path) -> None:
    """Verifica creación, guardado de presupuesto y clonación completa de proyectos."""
    motor = inicializar_base_datos(tmp_path / "multiproy.sqlite")
    try:
        p1 = guardar_proyecto(
            motor,
            identificador="OBRA-2026-A",
            nombre="Puente Río Paute",
            ubicacion="Azuay",
            contratista="Constructora Andes",
            porcentaje_indirectos=Decimal("18.5"),
        )
        guardar_presupuesto_en_bd(
            motor,
            [
                CapituloEntrada(
                    "01",
                    "INFRAESTRUCTURA",
                    items=[
                        ItemPresupuestoEntrada(
                            "HOR-280", "1.1", "Hormigón estribos", "m3", Decimal("120"), Decimal("95.00")
                        )
                    ],
                )
            ],
            Decimal("18.5"),
            proyecto_id=p1,
        )

        p2 = duplicar_proyecto(motor, p1, "OBRA-2026-B", "Puente Río Paute (Alternativa B)")
        proyectos = listar_proyectos(motor)
        assert len(proyectos) >= 3  # default + A + B

        pres_clon = cargar_presupuesto_de_bd(motor, proyecto_id=p2)
        assert pres_clon is not None
        caps, ind = pres_clon
        assert len(caps) == 1
        assert caps[0].items[0].codigo == "HOR-280"
        assert ind == Decimal("18.500000")
    finally:
        motor.dispose()


def test_recalculo_masivo_y_union_de_bases(tmp_path: Path) -> None:
    """Verifica que al cambiar tarifa de un recurso, recalcular_base actualiza APUs y unir_bases fusiona."""
    motor = inicializar_base_datos(tmp_path / "bases.sqlite")
    try:
        base_a = obtener_o_crear_base_default(motor)
        apu1 = calcular_apu(
            "HOR-210",
            "Hormigón 210",
            "m3",
            [LineaApuEntrada("MAT-CEM", "Cemento", "saco", "MAT", Decimal("7"), Decimal("8.00"))],
        )
        guardar_apu_en_bd(motor, apu1, base_id=base_a)
        assert listar_apus(motor, base_a)[0].costo_directo == Decimal("56.000000")

        # Sube el cemento de 8.00 a 10.00 USD -> el recálculo masivo debe llevar el APU a 70.00
        guardar_recurso(motor, base_a, "MAT", "MAT-CEM", "Cemento", "saco", Decimal("10.00"))
        n_act = recalcular_base_precios(motor, base_a)
        assert n_act == 1
        assert listar_apus(motor, base_a)[0].costo_directo == Decimal("70.000000")

        # Crear base B con otro APU y unirla dentro de base A
        base_b = crear_base_precios(motor, "BASE-VIAL", "Base Vial 2026")
        apu2 = calcular_apu(
            "ASF-01",
            "Carpeta asfáltica",
            "m2",
            [LineaApuEntrada("MAT-ASF", "Asfalto", "gal", "MAT", Decimal("2"), Decimal("5.00"))],
        )
        guardar_apu_en_bd(motor, apu2, base_id=base_b)

        union = unir_bases_precios(motor, base_b, base_a, sobrescribir=False)
        assert union.recursos_copiados == 1
        assert union.apus_copiados == 1
        assert len(listar_recursos(motor, base_a)) == 2
        assert len(listar_apus(motor, base_a)) == 2
    finally:
        motor.dispose()


def test_flujo_ui_proyectos_y_base_maestra(qtbot, tmp_path: Path) -> None:
    """Verifica en Qt6 activar un proyecto y abrir un APU desde la Base de Precios al Editor."""
    motor = inicializar_base_datos(tmp_path / "ui_fase6.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        # Guardar el APU actual en la base y verificar que aparece en la Biblioteca
        ventana.aceptar_datos_de_ejemplo()
        ventana.guardar_todo_en_bd()
        assert ventana.mod_base_precios.tabla_apus.rowCount() == 1
        assert ventana.mod_base_precios.tabla_recursos.rowCount() == 4

        # Seleccionar el APU en Biblioteca y abrirlo en el Editor
        ventana.mod_base_precios.tabla_apus.selectRow(0)
        ventana.mod_base_precios.abrir_apu_seleccionado()
        assert ventana.pestanas.currentWidget() is ventana.mod_apu

        # Crear y activar un segundo proyecto desde ModuloProyectosWidget
        ventana.mod_proyectos._preparar_nuevo()
        ventana.mod_proyectos.entrada_identificador.setText("PROY-VIAL-01")
        ventana.mod_proyectos.entrada_nombre.setText("Vía Cuenca - Girón")
        ventana.mod_proyectos.guardar_actual()
        assert ventana.mod_proyectos.tabla.rowCount() == 2

        ventana.mod_proyectos.tabla.selectRow(1)
        ventana.mod_proyectos.activar_seleccionado()
        assert "Vía Cuenca - Girón" in ventana.windowTitle()
        assert ventana.pestanas.currentWidget() is ventana.mod_presupuesto
    finally:
        motor.dispose()
