"""Pruebas unitarias de la capa de datos SQLite/SQLAlchemy 2.0 y del migrador legacy."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.migrador_legacy import migrar_indices_pro
from src.datos.modelos import (
    AnalisisPrecioUnitario,
    BasePrecios,
    ComponenteApu,
    IndicePrecio,
    Recurso,
    ValorIndicePrecio,
    VersionIndices,
)

RUTA_INDICES_PRO = Path(__file__).resolve().parent / "recursos" / "Indices.pro"


def test_integridad_referencial_sqlite(tmp_path: Path) -> None:
    """Verifica que PRAGMA foreign_keys = ON impida insertar registros huérfanos."""
    motor = inicializar_base_datos(tmp_path / "prueba_fk.sqlite")
    try:
        with pytest.raises(IntegrityError):
            with abrir_sesion(motor) as sesion:
                sesion.add(
                    ValorIndicePrecio(
                        indice_id=999999,
                        anio=2026,
                        mes=1,
                        valor=Decimal("100.250000"),
                    )
                )
    finally:
        motor.dispose()


def test_precision_decimal_en_apu(tmp_path: Path) -> None:
    """Verifica persistencia exacta de Decimal sin deriva binaria de float."""
    motor = inicializar_base_datos(tmp_path / "prueba_apu.sqlite")
    try:
        with abrir_sesion(motor) as sesion:
            base = BasePrecios(codigo="BASE-01", nombre="Base Civil Prueba")
            sesion.add(base)
            sesion.flush()

            cemento = Recurso(
                base_precios_id=base.id,
                tipo="MAT",
                codigo="MAT-001",
                descripcion="Cemento Portland saco 50 kg",
                unidad="saco",
                precio_base=Decimal("8.350000"),
            )
            apu = AnalisisPrecioUnitario(
                base_precios_id=base.id,
                codigo="APU-001",
                descripcion="Hormigón simple f'c=210 kg/cm2",
                unidad="m3",
            )
            sesion.add_all([cemento, apu])
            sesion.flush()

            sesion.add(
                ComponenteApu(
                    analisis_id=apu.id,
                    recurso_id=cemento.id,
                    grupo="MAT",
                    cantidad=Decimal("7.150000"),
                    rendimiento=Decimal("1.000000"),
                    orden=1,
                )
            )

        with abrir_sesion(motor) as sesion:
            comp = sesion.scalar(select(ComponenteApu))
            assert comp is not None
            assert comp.cantidad == Decimal("7.150000")
            assert comp.recurso is not None
            assert comp.recurso.precio_base == Decimal("8.350000")
            assert comp.cantidad * comp.recurso.precio_base == Decimal("59.702500000000")
    finally:
        motor.dispose()


@pytest.mark.skipif(not RUTA_INDICES_PRO.exists(), reason="Indices.pro de referencia no presente")
def test_migracion_completa_e_idempotente_indices_pro(tmp_path: Path) -> None:
    """Migra Indices.pro real y valida conteo exacto (253 índices, 25 759 valores) e idempotencia."""
    motor = inicializar_base_datos(tmp_path / "indices_migrados.sqlite")
    try:
        res1 = migrar_indices_pro(RUTA_INDICES_PRO, motor)
        assert res1.versiones_importadas == 1
        assert res1.indices_importados == 253
        assert res1.valores_importados == 25759
        assert res1.registros_omitidos == 0

        # Segunda ejecución: debe ser 100 % idempotente (0 duplicados)
        res2 = migrar_indices_pro(RUTA_INDICES_PRO, motor)
        assert res2.versiones_importadas == 0
        assert res2.indices_importados == 0
        assert res2.valores_importados == 0

        with abrir_sesion(motor) as sesion:
            assert sesion.scalar(select(func.count(VersionIndices.id))) == 1
            assert sesion.scalar(select(func.count(IndicePrecio.id))) == 253
            assert sesion.scalar(select(func.count(ValorIndicePrecio.id))) == 25759
    finally:
        motor.dispose()
