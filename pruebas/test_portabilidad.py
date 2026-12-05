"""Pruebas de exportación e importación de proyecto completo (fase F7)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.aplicacion import VentanaPrincipalSispru
from src.datos.modelos import Proyecto
from src.datos.portabilidad import (
    ErrorPortabilidad,
    exportar_proyecto,
    importar_proyecto,
)
from src.datos.repositorios import (
    cargar_cronograma_de_bd,
    cargar_formula_de_bd,
    cargar_planilla_de_bd,
    cargar_presupuesto_de_bd,
    guardar_cronograma_en_bd,
    guardar_formula_en_bd,
    guardar_planilla_en_bd,
    guardar_presupuesto_en_bd,
    guardar_proyecto,
)
from src.nucleo.cronograma import ActividadEntrada, EnlaceEntrada
from src.nucleo.presupuesto import CapituloEntrada, ItemPresupuestoEntrada
from src.nucleo.reajuste import TerminoFormulaEntrada


def _proyecto_completo(motor) -> int:
    proyecto_id = guardar_proyecto(
        motor,
        identificador="OBRA-PORTABLE",
        nombre="Proyecto portable",
        ubicacion="Azuay",
        contratista="Constructora",
        porcentaje_indirectos=Decimal("18.5"),
        codigo_cpc="CPC-01",
    )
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
        enlaces=[EnlaceEntrada("RUB-1", "RUB-2", tipo="FS", posposicion_dias=1)],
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
    guardar_planilla_en_bd(
        motor,
        1,
        [("RUB-1", Decimal("4"), Decimal("112.575"))],
        proyecto_id=proyecto_id,
        porcentaje_anticipo=Decimal("30"),
        descuentos=[("Anticipo", Decimal("10"), Decimal("45"))],
    )
    return proyecto_id


def test_exportar_e_importar_proyecto_completo(tmp_path: Path) -> None:
    """El proyecto importado reproduce presupuesto, cronograma, fórmula y planilla."""
    origen = inicializar_base_datos(tmp_path / "origen.sqlite")
    destino = inicializar_base_datos(tmp_path / "destino.sqlite")
    try:
        proyecto_id = _proyecto_completo(origen)
        ruta = exportar_proyecto(origen, tmp_path / "obra.sispru", proyecto_id=proyecto_id)
        assert ruta.exists()

        nuevo_id = importar_proyecto(destino, ruta)

        with abrir_sesion(destino) as sesion:
            total = sesion.scalar(select(func.count()).select_from(Proyecto))
        assert total == 1

        with abrir_sesion(destino) as sesion:
            proyecto = sesion.get(Proyecto, nuevo_id)
            assert proyecto is not None
            assert proyecto.identificador == "OBRA-PORTABLE-IMP"
            assert proyecto.codigo_cpc == "CPC-01"
            assert proyecto.porcentaje_indirectos == Decimal("18.500000")

        presupuesto = cargar_presupuesto_de_bd(destino, proyecto_id=nuevo_id)
        assert presupuesto is not None
        capitulos, indirectos = presupuesto
        assert len(capitulos) == 1
        assert [item.codigo for item in capitulos[0].items] == ["RUB-1", "RUB-2"]
        assert capitulos[0].items[0].cantidad == Decimal("10.000000")
        assert indirectos == Decimal("18.500000")

        cronograma = cargar_cronograma_de_bd(destino, proyecto_id=nuevo_id)
        assert cronograma is not None
        fecha, actividades, enlaces = cronograma
        assert fecha.isoformat() == "2026-01-05"
        assert [actividad.codigo for actividad in actividades] == ["RUB-1", "RUB-2"]
        assert len(enlaces) == 1
        assert enlaces[0].posposicion_dias == 1

        formula = cargar_formula_de_bd(destino, proyecto_id=nuevo_id)
        assert formula is not None
        terminos, coeficientes = formula
        assert [termino.termino for termino in terminos] == ["B", "X"]
        assert coeficientes == [Decimal("0.750000"), Decimal("0.250000")]

        planilla = cargar_planilla_de_bd(destino, numero=1, proyecto_id=nuevo_id)
        assert planilla is not None
        assert planilla.porcentaje_anticipo == Decimal("30.000000")
        assert [item[0] for item in planilla.items] == ["RUB-1"]
        assert planilla.descuentos == [("Anticipo", Decimal("10.000000"), Decimal("45.000000"))]
    finally:
        origen.dispose()
        destino.dispose()


def test_version_de_esquema_distinta_se_rechaza_sin_escribir(tmp_path: Path) -> None:
    """Una versión distinta impide la importación y no crea proyectos."""
    origen = inicializar_base_datos(tmp_path / "origen_v.sqlite")
    destino = inicializar_base_datos(tmp_path / "destino_v.sqlite")
    try:
        proyecto_id = _proyecto_completo(origen)
        ruta = exportar_proyecto(origen, tmp_path / "v.sispru", proyecto_id=proyecto_id)

        documento = json.loads(ruta.read_text(encoding="utf-8"))
        documento["version_esquema"] = 99
        ruta.write_text(json.dumps(documento), encoding="utf-8")

        with pytest.raises(ErrorPortabilidad):
            importar_proyecto(destino, ruta)

        with abrir_sesion(destino) as sesion:
            total = sesion.scalar(select(func.count()).select_from(Proyecto))
        assert total == 0
    finally:
        origen.dispose()
        destino.dispose()


def test_formato_incorrecto_se_rechaza(tmp_path: Path) -> None:
    """Un JSON con otro formato no se considera proyecto de SISPRU."""
    ruta = tmp_path / "ajeno.json"
    ruta.write_text(json.dumps({"formato": "otro", "version_esquema": 2}), encoding="utf-8")
    motor = inicializar_base_datos(tmp_path / "ajeno.sqlite")
    try:
        with pytest.raises(ErrorPortabilidad):
            importar_proyecto(motor, ruta)
    finally:
        motor.dispose()


def test_json_invalido_se_rechaza(tmp_path: Path) -> None:
    """Un archivo que no es JSON produce un error de portabilidad, no una excepción cruda."""
    ruta = tmp_path / "roto.sispru"
    ruta.write_text("{ esto no es json", encoding="utf-8")
    motor = inicializar_base_datos(tmp_path / "roto.sqlite")
    try:
        with pytest.raises(ErrorPortabilidad):
            importar_proyecto(motor, ruta)
    finally:
        motor.dispose()


def test_acciones_de_portabilidad_en_la_ventana(qtbot, tmp_path: Path) -> None:
    """La ventana ofrece exportar e importar proyecto."""
    motor = inicializar_base_datos(tmp_path / "ventana_portabilidad.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        assert ventana.accion_exportar_proyecto is not None
        assert ventana.accion_importar_proyecto is not None
    finally:
        motor.dispose()


def test_fallo_a_mitad_no_deja_proyecto(tmp_path: Path) -> None:
    """Si el cronograma es inválido, el proyecto recién creado se elimina."""
    origen = inicializar_base_datos(tmp_path / "origen_f.sqlite")
    destino = inicializar_base_datos(tmp_path / "destino_f.sqlite")
    try:
        proyecto_id = _proyecto_completo(origen)
        ruta = exportar_proyecto(origen, tmp_path / "f.sispru", proyecto_id=proyecto_id)

        documento = json.loads(ruta.read_text(encoding="utf-8"))
        documento["cronograma"]["enlaces"][0]["codigo_sucesora"] = "NO-EXISTE"
        ruta.write_text(json.dumps(documento), encoding="utf-8")

        with pytest.raises(ValueError):
            importar_proyecto(destino, ruta)

        with abrir_sesion(destino) as sesion:
            total = sesion.scalar(select(func.count()).select_from(Proyecto))
        assert total == 0
    finally:
        origen.dispose()
        destino.dispose()
