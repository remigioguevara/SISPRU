"""Prueba de aceptación de extremo a extremo (PC-05).

Recorre el flujo real del sistema con datos de la propia plantilla:

importar plantilla → APU → presupuesto → cronograma → fórmula → planilla →
guardar → exportar PDF/Excel → exportar ``.sispru`` → importar en base limpia.

No comprueba solo que no falle: compara cifras entre etapas.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from openpyxl import load_workbook
from sqlalchemy import select

from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.importador_excel import (
    generar_plantilla_excel_importacion,
    importar_excel_a_sqlite,
)
from src.datos.modelos import Proyecto
from src.datos.portabilidad import exportar_proyecto, importar_proyecto
from src.datos.repositorios import (
    cargar_cronograma_de_bd,
    cargar_formula_de_bd,
    cargar_planilla_de_bd,
    cargar_presupuesto_de_bd,
    cargar_ultimo_apu,
    guardar_cronograma_en_bd,
    guardar_formula_en_bd,
    guardar_planilla_en_bd,
)
from src.nucleo.apu import calcular_apu
from src.nucleo.cronograma import (
    ActividadEntrada,
    EnlaceEntrada,
    calcular_cronograma_valorado,
)
from src.nucleo.presupuesto import calcular_presupuesto
from src.nucleo.reajuste import (
    TerminoFormulaEntrada,
    calcular_coeficientes_polinomica,
)
from src.reportes.exportador_excel import exportar_presupuesto_excel
from src.reportes.generador_pdf import generar_pdf_presupuesto


def test_flujo_completo_de_aceptacion(tmp_path: Path) -> None:
    """El sistema produce cifras coherentes de punta a punta y las conserva al exportar."""
    # 1. Importar la plantilla oficial (APU + presupuesto).
    plantilla = generar_plantilla_excel_importacion(tmp_path / "plantilla.xlsx")
    motor = inicializar_base_datos(tmp_path / "obra.sqlite")
    motor_destino = inicializar_base_datos(tmp_path / "obra_importada.sqlite")
    try:
        importacion = importar_excel_a_sqlite(plantilla, motor)
        assert importacion.errores == []
        assert importacion.apus_importados == 1
        assert importacion.capitulos_importados == 2
        assert importacion.rubros_importados == 3

        # 2. APU: el precio unitario calculado debe ser 84.00 (CD 70 + 20 %).
        apu_bd = cargar_ultimo_apu(motor)
        assert apu_bd is not None
        codigo_apu, descripcion_apu, unidad_apu, lineas = apu_bd
        resultado_apu = calcular_apu(
            codigo_apu, descripcion_apu, unidad_apu, lineas, Decimal("20")
        )
        assert resultado_apu.costo_directo == Decimal("70.0000")
        assert resultado_apu.precio_unitario == Decimal("84.00")

        # 3. Presupuesto: mismo precio unitario para el rubro que usa ese APU.
        presupuesto_bd = cargar_presupuesto_de_bd(motor)
        assert presupuesto_bd is not None
        capitulos, indirectos = presupuesto_bd
        assert indirectos == Decimal("20.000000")
        resultado_presupuesto = calcular_presupuesto(
            capitulos, porcentaje_indirectos=indirectos, porcentaje_iva=Decimal("15")
        )
        rubro_hormigon = next(
            item
            for capitulo in resultado_presupuesto.capitulos
            for item in capitulo.items
            if item.codigo == "HOR-210"
        )
        assert rubro_hormigon.precio_unitario == resultado_apu.precio_unitario

        # 4. Cronograma: una actividad por rubro, encadenadas, con ruta crítica.
        rubros = [
            item for capitulo in capitulos for item in capitulo.items
        ]
        actividades = [
            ActividadEntrada(
                codigo=item.codigo,
                descripcion=item.descripcion,
                duracion_dias=5,
                costo_total=(item.cantidad * item.costo_directo_unitario).quantize(
                    Decimal("0.01")
                ),
            )
            for item in rubros
        ]
        enlaces = [
            EnlaceEntrada(rubros[i].codigo, rubros[i + 1].codigo)
            for i in range(len(rubros) - 1)
        ]
        cronograma = calcular_cronograma_valorado(
            date(2026, 1, 5), actividades, enlaces
        )
        suma_costos = sum((act.costo_total for act in actividades), Decimal("0"))
        assert cronograma.monto_total_programado == suma_costos
        assert len(cronograma.ruta_critica) == len(actividades)
        assert cronograma.periodos[-1].porcentaje_acumulado == Decimal("100.0000")

        # 5. Fórmula polinómica a partir de los costos del presupuesto.
        terminos = [
            TerminoFormulaEntrada(
                termino=letra,
                descripcion=f"Componente {letra}/1",
                costo_directo=suma,
            )
            for letra, suma in zip(
                ("B", "C", "D"),
                (
                    sum((i.cantidad * i.costo_directo_unitario for i in rubros), Decimal("0")) / 3,
                    sum((i.cantidad * i.costo_directo_unitario for i in rubros), Decimal("0")) / 3,
                    sum((i.cantidad * i.costo_directo_unitario for i in rubros), Decimal("0")) / 3,
                ),
                strict=True,
            )
        ]
        formula = calcular_coeficientes_polinomica(terminos, termino_ajuste="D")
        assert formula.suma_coeficientes == Decimal("1.000")

        # 6. Persistencia: guardar cronograma, fórmula y planilla.
        with abrir_sesion(motor) as sesion:
            proyecto = sesion.scalar(select(Proyecto))
            assert proyecto is not None
            proyecto_id = proyecto.id

        guardar_cronograma_en_bd(
            motor, date(2026, 1, 5), actividades, proyecto_id=proyecto_id, enlaces=enlaces
        )
        guardar_formula_en_bd(
            motor,
            terminos,
            [termino.coeficiente for termino in formula.terminos],
            proyecto_id=proyecto_id,
        )
        guardar_planilla_en_bd(
            motor,
            1,
            [
                (item.codigo, item.cantidad, item.costo_directo_unitario * Decimal("1.2"))
                for item in rubros[:2]
            ],
            proyecto_id=proyecto_id,
            porcentaje_anticipo=Decimal("30"),
        )

        # 7. Exportar reportes.
        ruta_pdf = generar_pdf_presupuesto(
            resultado_presupuesto, "Obra de aceptación", tmp_path / "presupuesto.pdf"
        )
        assert ruta_pdf.read_bytes().startswith(b"%PDF")

        ruta_xlsx = exportar_presupuesto_excel(
            resultado_presupuesto, "Obra de aceptación", tmp_path / "presupuesto.xlsx"
        )
        libro = load_workbook(ruta_xlsx)
        assert "Presupuesto" in libro.sheetnames

        # 8. Exportar el proyecto completo e importarlo en una base limpia.
        ruta_proyecto = exportar_proyecto(
            motor, tmp_path / "obra.sispru", proyecto_id=proyecto_id
        )
        nuevo_id = importar_proyecto(motor_destino, ruta_proyecto)

        with abrir_sesion(motor_destino) as sesion:
            importado = sesion.get(Proyecto, nuevo_id)
            assert importado is not None
            assert importado.identificador.endswith("-IMP")

        presupuesto_importado = cargar_presupuesto_de_bd(
            motor_destino, proyecto_id=nuevo_id
        )
        assert presupuesto_importado is not None
        capitulos_imp, indirectos_imp = presupuesto_importado
        recalculado = calcular_presupuesto(
            capitulos_imp,
            porcentaje_indirectos=indirectos_imp,
            porcentaje_iva=Decimal("15"),
        )
        assert recalculado.total_general == resultado_presupuesto.total_general

        cronograma_importado = cargar_cronograma_de_bd(
            motor_destino, proyecto_id=nuevo_id
        )
        assert cronograma_importado is not None
        _, actividades_imp, enlaces_imp = cronograma_importado
        assert len(actividades_imp) == len(actividades)
        assert sum((a.costo_total for a in actividades_imp), Decimal("0")) == suma_costos
        assert len(enlaces_imp) == len(enlaces)

        formula_importada = cargar_formula_de_bd(motor_destino, proyecto_id=nuevo_id)
        assert formula_importada is not None
        terminos_imp, coeficientes_imp = formula_importada
        assert [t.termino for t in terminos_imp] == ["B", "C", "D"]
        assert coeficientes_imp == [t.coeficiente for t in formula.terminos]

        planilla_importada = cargar_planilla_de_bd(
            motor_destino, numero=1, proyecto_id=nuevo_id
        )
        assert planilla_importada is not None
        assert planilla_importada.porcentaje_anticipo == Decimal("30.000000")
        assert len(planilla_importada.items) == 2
    finally:
        motor.dispose()
        motor_destino.dispose()
