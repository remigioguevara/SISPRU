"""Pruebas de multidisciplinariedad: catálogo jerárquico y rubro compartido (E1).

La disciplina es un uso, no la identidad del rubro: un pozo de revisión se define
una vez y se etiqueta para civil, eléctrica y telecom a la vez. Las especialidades
se anidan (``ELECTRICA.DISTRIBUCION``) y la visibilidad se resuelve por ruta.
"""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.modelos import Proyecto
from src.datos.repositorios import (
    asignar_disciplinas_apu,
    guardar_apu_en_bd,
    guardar_proyecto,
    listar_apus_por_disciplina,
    listar_disciplinas,
    obtener_o_crear_base_default,
)
from src.nucleo.apu import LineaApuEntrada, calcular_apu


def _apu(codigo: str) -> object:
    linea = LineaApuEntrada(
        codigo_recurso="MAT-1",
        descripcion="Material base",
        unidad="u",
        grupo="MAT",
        cantidad=Decimal("1"),
        tarifa=Decimal("10"),
    )
    return calcular_apu(codigo, f"Rubro {codigo}", "u", [linea])


def test_la_migracion_siembra_disciplinas_anidadas(tmp_path: Path) -> None:
    """La base nueva trae tres disciplinas madre y sus especialidades."""
    motor = inicializar_base_datos(tmp_path / "disciplinas.sqlite")
    try:
        disciplinas = listar_disciplinas(motor)
        por_codigo = {codigo: (nombre, padre) for codigo, nombre, padre in disciplinas}

        assert len(disciplinas) == 12
        assert por_codigo["CIVIL"] == ("Obra civil", None)
        assert por_codigo["ELECTRICA"] == ("Eléctrica", None)
        assert por_codigo["TELECOM"] == ("Telecomunicaciones", None)
        assert por_codigo["ELECTRICA.DISTRIBUCION"] == ("Distribución", "ELECTRICA")
        assert por_codigo["TELECOM.FIBRA_OPTICA"] == ("Fibra óptica", "TELECOM")
        assert por_codigo["CIVIL.MOVIMIENTO_TIERRA"] == (
            "Movimiento de tierras",
            "CIVIL",
        )
    finally:
        motor.dispose()


def test_rubro_compartido_visible_en_varias_disciplinas(tmp_path: Path) -> None:
    """El pozo de revisión aparece en civil, eléctrica y telecom sin duplicarse."""
    motor = inicializar_base_datos(tmp_path / "compartido.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        pozo = guardar_apu_en_bd(motor, _apu("POZO-01"), base_id=base)
        electrico = guardar_apu_en_bd(motor, _apu("ELEC-01"), base_id=base)
        telecom = guardar_apu_en_bd(motor, _apu("TEL-01"), base_id=base)

        asignar_disciplinas_apu(motor, pozo, ["CIVIL", "ELECTRICA", "TELECOM"])
        asignar_disciplinas_apu(motor, electrico, ["ELECTRICA"])
        asignar_disciplinas_apu(motor, telecom, ["TELECOM"])

        civil = [a.codigo for a in listar_apus_por_disciplina(motor, base, "CIVIL")]
        electrica = [a.codigo for a in listar_apus_por_disciplina(motor, base, "ELECTRICA")]
        telecomunicaciones = [
            a.codigo for a in listar_apus_por_disciplina(motor, base, "TELECOM")
        ]

        assert civil == ["POZO-01"]
        assert electrica == ["ELEC-01", "POZO-01"]
        assert telecomunicaciones == ["POZO-01", "TEL-01"]
        assert len(listar_apus_por_disciplina(motor, base)) == 3
    finally:
        motor.dispose()


def test_visibilidad_por_profundidad(tmp_path: Path) -> None:
    """Lo etiquetado en la madre aparece en sus especialidades y viceversa."""
    motor = inicializar_base_datos(tmp_path / "anidado.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        pozo = guardar_apu_en_bd(motor, _apu("POZO-01"), base_id=base)
        fibra = guardar_apu_en_bd(motor, _apu("FO-01"), base_id=base)
        datos = guardar_apu_en_bd(motor, _apu("DATOS-01"), base_id=base)

        asignar_disciplinas_apu(motor, pozo, ["CIVIL", "ELECTRICA"])
        asignar_disciplinas_apu(motor, fibra, ["TELECOM.FIBRA_OPTICA"])
        asignar_disciplinas_apu(motor, datos, ["TELECOM.DATOS"])

        # Un rubro de la madre (ELECTRICA) se ofrece en la especialidad.
        en_puesta_a_tierra = [
            a.codigo
            for a in listar_apus_por_disciplina(
                motor, base, "ELECTRICA.PUESTA_A_TIERRA"
            )
        ]
        assert "POZO-01" in en_puesta_a_tierra

        # Un rubro de la especialidad se ofrece al filtrar por la madre.
        en_telecom = [
            a.codigo for a in listar_apus_por_disciplina(motor, base, "TELECOM")
        ]
        assert en_telecom == ["DATOS-01", "FO-01"]

        # Pero no se cruza entre especialidades hermanas.
        solo_fibra = [
            a.codigo
            for a in listar_apus_por_disciplina(
                motor, base, "TELECOM.FIBRA_OPTICA"
            )
        ]
        assert solo_fibra == ["FO-01"]
        solo_datos = [
            a.codigo for a in listar_apus_por_disciplina(motor, base, "TELECOM.DATOS")
        ]
        assert solo_datos == ["DATOS-01"]
    finally:
        motor.dispose()


def test_rubro_sin_disciplina_es_comun(tmp_path: Path) -> None:
    """Un rubro sin etiqueta se ofrece a todas las disciplinas."""
    motor = inicializar_base_datos(tmp_path / "comun.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        guardar_apu_en_bd(motor, _apu("EXC-01"), base_id=base)

        for disciplina in ("CIVIL", "ELECTRICA", "TELECOM", "TELECOM.FIBRA_OPTICA"):
            visibles = [
                a.codigo for a in listar_apus_por_disciplina(motor, base, disciplina)
            ]
            assert visibles == ["EXC-01"]
    finally:
        motor.dispose()


def test_disciplina_desconocida_se_rechaza(tmp_path: Path) -> None:
    """No se puede etiquetar con una disciplina que no existe."""
    motor = inicializar_base_datos(tmp_path / "desconocida.sqlite")
    try:
        base = obtener_o_crear_base_default(motor)
        apu_id = guardar_apu_en_bd(motor, _apu("RUB-01"), base_id=base)
        with pytest.raises(ValueError, match="desconocidas"):
            asignar_disciplinas_apu(motor, apu_id, ["CIVIL", "MECANICA"])
    finally:
        motor.dispose()


def test_proyecto_guarda_su_disciplina(tmp_path: Path) -> None:
    """El proyecto declara la disciplina principal para filtrar su catálogo."""
    motor = inicializar_base_datos(tmp_path / "proyecto.sqlite")
    try:
        proyecto_id = guardar_proyecto(
            motor,
            identificador="OBRA-ELEC",
            nombre="Proyecto eléctrico",
            disciplina="ELECTRICA.DISTRIBUCION",
        )
        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, proyecto_id)
            assert proyecto is not None
            assert proyecto.disciplina == "ELECTRICA.DISTRIBUCION"

        predeterminado = guardar_proyecto(
            motor, identificador="OBRA-CIVIL", nombre="Proyecto civil"
        )
        with abrir_sesion(motor) as sesion:
            proyecto = sesion.get(Proyecto, predeterminado)
            assert proyecto is not None
            assert proyecto.disciplina == "CIVIL"
    finally:
        motor.dispose()
