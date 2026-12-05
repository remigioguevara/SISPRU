"""Pruebas de las semillas de rubros por disciplina (E2)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.datos.repositorios import (
    listar_apus_por_disciplina,
    obtener_o_crear_base_default,
)
from src.datos.semillas import importar_semilla, importar_semillas


def _codigos(motor, base: int, disciplina: str | None = None) -> set[str]:
    return {
        apu.codigo
        for apu in listar_apus_por_disciplina(motor, base, disciplina)
    }


def test_semillas_cargan_por_disciplina(tmp_path: Path) -> None:
    """Cada disciplina recibe sus rubros típicos más los comunes."""
    motor = inicializar_base_datos(tmp_path / "semillas.sqlite")
    try:
        resultados = importar_semillas(motor)
        assert sum(resultado.apus_importados for resultado in resultados) == 35

        base = obtener_o_crear_base_default(motor)
        assert len(_codigos(motor, base, "CIVIL")) == 15
        assert len(_codigos(motor, base, "ELECTRICA")) == 15
        assert len(_codigos(motor, base, "TELECOM")) == 15

        # El pozo de revisión es común a las tres.
        for disciplina in ("CIVIL", "ELECTRICA", "TELECOM"):
            assert "COM-001" in _codigos(motor, base, disciplina)

        # Un rubro exclusivo de civil no aparece en telecom.
        assert "CIV-001" not in _codigos(motor, base, "TELECOM")
        assert "TEL-001" not in _codigos(motor, base, "CIVIL")
    finally:
        motor.dispose()


def test_semillas_son_idempotentes(tmp_path: Path) -> None:
    """Cargar dos veces actualiza los rubros, no los duplica."""
    motor = inicializar_base_datos(tmp_path / "idempotente.sqlite")
    try:
        importar_semillas(motor)
        base = obtener_o_crear_base_default(motor)
        primera = len(_codigos(motor, base))
        importar_semillas(motor)
        assert len(_codigos(motor, base)) == primera == 35
    finally:
        motor.dispose()


def test_semilla_con_grupo_invalido_se_rechaza(tmp_path: Path) -> None:
    """Un grupo desconocido en el JSON produce un error explícito."""
    ruta = tmp_path / "mala.json"
    ruta.write_text(
        json.dumps(
            {
                "disciplina": "CIVIL",
                "rubros": [
                    {
                        "codigo": "X-1",
                        "descripcion": "Rubro inválido",
                        "unidad": "u",
                        "componentes": [
                            {"grupo": "XX", "codigo": "R", "cantidad": "1", "tarifa": "1"}
                        ],
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    motor = inicializar_base_datos(tmp_path / "mala.sqlite")
    try:
        with pytest.raises(ValueError, match="grupo"):
            importar_semilla(motor, ruta)
    finally:
        motor.dispose()


def test_accion_de_semillas_en_la_ventana(qtbot, tmp_path: Path) -> None:
    """La ventana ofrece cargar semillas desde el menú Archivo."""
    motor = inicializar_base_datos(tmp_path / "ventana_semillas.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)
        assert ventana.accion_cargar_semillas is not None
        assert ventana.accion_cargar_semillas.text().startswith("Cargar semillas")
    finally:
        motor.dispose()
