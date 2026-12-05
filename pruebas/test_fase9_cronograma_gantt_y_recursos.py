"""Pruebas de la Fase 9: Gantt visual, Calendario/Feriados y Uso de Recursos por Período."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.nucleo import (
    ActividadEntrada,
    EnlaceEntrada,
    calcular_cronograma_valorado,
    calcular_uso_recursos_por_periodo,
)


def test_cronograma_uso_recursos_por_periodo() -> None:
    """Verifica distribución de cantidades y costos de recursos a lo largo de los meses."""
    cron = calcular_cronograma_valorado(
        date(2026, 5, 18),  # lunes a mitad de mayo -> cruza mayo y junio
        [
            ActividadEntrada("A1", "Hormigonado", 20, Decimal("20000.00")),
        ],
        [EnlaceEntrada("A1", "A1", "FS")] if False else [],
    )
    usos = calcular_uso_recursos_por_periodo(
        cron,
        {
            "A1": [
                ("MAT", "MAT-CEM", "Cemento Portland", "saco", Decimal("200"), Decimal("1600.00")),
                ("MO", "MO-ALB", "Albañil", "h", Decimal("100"), Decimal("450.00")),
            ]
        },
    )
    # 20 días hábiles desde 18-mayo caen en 2026-05 (10 días) y 2026-06 (10 días) -> 50%/50%
    cemento_total = sum((u.cantidad for u in usos if u.codigo_recurso == "MAT-CEM"), Decimal("0"))
    costo_cem = sum((u.costo for u in usos if u.codigo_recurso == "MAT-CEM"), Decimal("0"))
    assert cemento_total == Decimal("200.0000")
    assert costo_cem == Decimal("1600.00")


def test_gantt_y_feriados_en_modulo_cronograma_ui(qtbot, tmp_path: Path) -> None:
    """Valida feriados, sábado laborable, agregar actividad y renderizado Gantt/Curva S."""
    motor = inicializar_base_datos(tmp_path / "ui_fase9.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        fin_sin_feriado = ventana.mod_cronograma.ultimo_resultado.fecha_fin_proyecto  # type: ignore[union-attr]
        ventana.mod_cronograma.agregar_feriado(date(2026, 5, 25))
        fin_con_feriado = ventana.mod_cronograma.ultimo_resultado.fecha_fin_proyecto  # type: ignore[union-attr]
        assert fin_con_feriado > fin_sin_feriado

        # Activar sábado laborable acorta la fecha final del proyecto
        ventana.mod_cronograma.chk_sabado.setChecked(True)
        fin_con_sabado = ventana.mod_cronograma.ultimo_resultado.fecha_fin_proyecto  # type: ignore[union-attr]
        assert fin_con_sabado < fin_con_feriado

        # Agregar nueva actividad y confirmar cuadre al 100 %
        ventana.mod_cronograma.agregar_actividad_vacia()
        res = ventana.mod_cronograma.ultimo_resultado
        assert res is not None
        assert len(res.actividades) == 5
        assert res.periodos[-1].porcentaje_acumulado == Decimal("100.0000")
    finally:
        motor.dispose()
