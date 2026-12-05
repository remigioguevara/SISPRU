"""Reglas de disciplina: norma aplicable, unidades coherentes y portada del PDF."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.nucleo.disciplinas import (
    norma_de_disciplina,
    raiz_disciplina,
    validar_unidad,
)
from src.nucleo.presupuesto import (
    CapituloEntrada,
    ItemPresupuestoEntrada,
    calcular_presupuesto,
)
from src.reportes.generador_pdf import generar_pdf_presupuesto


def test_norma_por_disciplina_y_especialidad() -> None:
    """La norma se resuelve por la disciplina madre, también en especialidades."""
    assert "NEC" in norma_de_disciplina("CIVIL")
    assert norma_de_disciplina("ELECTRICA") == "NEC-SE-EL / ARCONEL"
    assert norma_de_disciplina("ELECTRICA.DISTRIBUCION") == "NEC-SE-EL / ARCONEL"
    assert norma_de_disciplina("TELECOM.FIBRA_OPTICA") == "ARCOTEL / NEC"
    assert norma_de_disciplina("MECANICA") == ""
    assert raiz_disciplina("TELECOM.DATOS") == "TELECOM"


def test_unidades_coherentes_no_advierten() -> None:
    """Las unidades habituales de cada disciplina pasan sin aviso."""
    assert validar_unidad("CIVIL", "m3") is None
    assert validar_unidad("ELECTRICA", "u") is None
    assert validar_unidad("TELECOM", "m") is None
    assert validar_unidad("TELECOM.FIBRA_OPTICA", "m") is None
    assert validar_unidad("CIVIL", "") is None
    assert validar_unidad("DESCONOCIDA", "m3") is None


def test_unidad_incoherente_advierte_sin_bloquear() -> None:
    """Una unidad atípica devuelve advertencia, no una excepción."""
    aviso = validar_unidad("TELECOM", "kg")
    assert aviso is not None
    assert "kg" in aviso
    assert "Telecom" in aviso

    aviso = validar_unidad("ELECTRICA.PUESTA_A_TIERRA", "m3")
    assert aviso is not None
    assert "no es habitual" in aviso


def test_pdf_incluye_la_disciplina(tmp_path: Path) -> None:
    """El generador acepta la disciplina y produce un PDF válido."""
    capitulos = [
        CapituloEntrada(
            codigo="01",
            descripcion="INSTALACIONES ELÉCTRICAS",
            items=[
                ItemPresupuestoEntrada(
                    "ELE-001", "1.1", "Punto de luz", "u", Decimal("10"), Decimal("25")
                )
            ],
        )
    ]
    resultado = calcular_presupuesto(
        capitulos, porcentaje_indirectos=Decimal("20"), porcentaje_iva=Decimal("15")
    )
    ruta = generar_pdf_presupuesto(
        resultado,
        "Obra eléctrica",
        tmp_path / "electrica.pdf",
        disciplina="ELECTRICA.DISTRIBUCION",
    )
    contenido = ruta.read_bytes()
    assert contenido.startswith(b"%PDF")
    assert len(contenido) > 1000
