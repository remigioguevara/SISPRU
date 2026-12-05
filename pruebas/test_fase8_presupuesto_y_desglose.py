"""Pruebas de la Fase 8: Editor Completo de Presupuesto y Desglose Consolidado en vivo."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.nucleo import ItemPresupuestoEntrada


def test_presupuesto_crud_capitulos_y_desglose_en_vivo(qtbot, tmp_path: Path) -> None:
    """Valida capítulos, subcapítulos, explosión automática de recursos desde Base Maestra y filtros."""
    motor = inicializar_base_datos(tmp_path / "ui_fase8.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        # Guardar el APU HOR-210 en la Base Maestra para que Presupuesto lo explote automáticamente
        ventana.aceptar_datos_de_ejemplo()
        ventana.guardar_todo_en_bd()
        ventana.mod_presupuesto.recalcular()

        # HOR-210 está en el presupuesto demo (45 m3) y ahora tiene su APU en SQLite -> 4 recursos en desglose
        desglose = ventana.mod_presupuesto.ultimo_desglose
        assert len(desglose) == 4
        assert ventana.mod_presupuesto.tabla_desglose.rowCount() == 4

        # Filtrar desglose por grupo MAT -> debe quedar solo 1 recurso (Cemento)
        ventana.mod_presupuesto.combo_filtro_desglose.setCurrentText("MAT")
        assert ventana.mod_presupuesto.tabla_desglose.rowCount() == 1
        ventana.mod_presupuesto.combo_filtro_desglose.setCurrentText("TODOS")

        # Agregar capítulo y subcapítulo
        ventana.mod_presupuesto.agregar_capitulo("02", "ACABADOS")
        ventana.mod_presupuesto.agregar_subcapitulo(1, "02.01", "PINTURA")
        ventana.mod_presupuesto.insertar_rubro_en_capitulo(
            1,
            ItemPresupuestoEntrada(
                "PIN-01", "2.1", "Pintura látex", "m2", Decimal("100"), Decimal("4.50")
            ),
        )
        assert len(ventana.mod_presupuesto.capitulos_entrada) == 2
        assert len(ventana.mod_presupuesto.capitulos_entrada[1].subcapitulos) == 1
        assert ventana.mod_presupuesto.arbol.topLevelItemCount() == 2
    finally:
        motor.dispose()
