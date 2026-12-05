"""Pruebas de la Fase 11B: Esquema LOSNCP, Parámetros SBU/CGE, Importador IPCO INEC y UI."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path

from sqlalchemy import select

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import abrir_sesion, inicializar_base_datos
from src.datos.importador_excel import (
    generar_plantilla_ipco_inec,
    importar_indices_ipco_inec,
)
from src.datos.modelos import IndicePrecio, ValorIndicePrecio
from src.datos.repositorios import (
    guardar_parametro_laboral_anual,
    guardar_proyecto,
    guardar_tarifa_salarial_cge,
    listar_parametros_laborales,
    listar_proyectos,
    listar_tarifas_salariales_cge,
)


def test_proyecto_normativo_losncp_y_parametros_laborales_cge(tmp_path: Path) -> None:
    """Verifica persistencia de campos LOSNCP (CPC, B0 -30d, VAE) y tabla salarial SBU/CGE."""
    motor = inicializar_base_datos(tmp_path / "fase11b.sqlite")
    try:
        proy_id = guardar_proyecto(
            motor,
            identificador="LICO-2026-001",
            nombre="Construcción de Puente Vehicular Río Yanuncay",
            codigo_cpc="532110011",
            regimen="OBRA_PUBLICA",
            tipo_procedimiento="LICITACION_OBRA",
            fecha_cierre_oferta=date(2026, 7, 31),
            porcentaje_vae_meta=Decimal("42.50"),
            renuncia_reajuste=False,
        )
        proyectos = {p.id: p for p in listar_proyectos(motor)}
        proy = proyectos[proy_id]
        assert proy.codigo_cpc == "532110011"
        assert proy.fecha_base_b0 == date(2026, 7, 1)
        assert proy.porcentaje_vae_meta == Decimal("42.500000")

        # Parámetros laborales anuales y cálculo de tarifa horaria real CGE
        param_id = guardar_parametro_laboral_anual(
            motor,
            anio=2026,
            sbu_mensual=Decimal("470.00"),
            observacion="Acuerdo Ministerial MDT 2026",
        )
        params = listar_parametros_laborales(motor)
        assert len(params) == 1
        assert params[0].anio == 2026
        assert params[0].sbu_mensual == Decimal("470.000000")

        _, tarifa_hora = guardar_tarifa_salarial_cge(
            motor,
            parametro_id=param_id,
            codigo_estructura="D2",
            descripcion="Albañil / Fierrero / Carpintero (Estructura D2)",
            salario_unificado_mensual=Decimal("485.00"),
        )
        assert tarifa_hora > Decimal("4.00")
        tarifas = listar_tarifas_salariales_cge(motor, param_id)
        assert len(tarifas) == 1
        assert tarifas[0].codigo_estructura == "D2"
        assert tarifas[0].tarifa_horaria_real_cache == tarifa_hora
    finally:
        motor.dispose()


def test_importador_ipco_inec_excel_y_csv(tmp_path: Path) -> None:
    """Valida generación de plantilla IPCO INEC e importación matricial (.xlsx) y larga (.csv)."""
    motor = inicializar_base_datos(tmp_path / "ipco.sqlite")
    try:
        ruta_xlsx = generar_plantilla_ipco_inec(tmp_path / "Plantilla_IPCO.xlsx")
        res_xlsx = importar_indices_ipco_inec(ruta_xlsx, motor)
        assert res_xlsx.indices_procesados == 3
        assert res_xlsx.valores_mensuales_guardados == 9

        # Importación CSV en formato largo
        ruta_csv = tmp_path / "ipco_largo.csv"
        ruta_csv.write_text(
            "Codigo;Descripcion;Categoria;Anio;Mes;Valor\n"
            "IPCO-HOR;Hormigón premezclado;1) Componente Principal;2026;4;154,80\n",
            encoding="utf-8",
        )
        res_csv = importar_indices_ipco_inec(ruta_csv, motor)
        assert res_csv.indices_procesados == 1
        assert res_csv.valores_mensuales_guardados == 1

        with abrir_sesion(motor) as sesion:
            total_indices = len(sesion.scalars(select(IndicePrecio)).all())
            total_valores = len(sesion.scalars(select(ValorIndicePrecio)).all())
            assert total_indices == 4
            assert total_valores == 10
    finally:
        motor.dispose()


def test_terminologia_ecuatoriana_ventana_principal(qtbot, tmp_path: Path) -> None:
    """Verifica pestañas y acciones IPCO INEC con la terminología propia de SISPRU."""
    motor = inicializar_base_datos(tmp_path / "ui_fase11b.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        titulos = [ventana.pestanas.tabText(i) for i in range(ventana.pestanas.count())]
        assert titulos == [
            "1. Proyectos y Procesos",
            "2. Catálogo Maestro de Precios",
            "3. Cálculos Auxiliares (Equipo, Mano de Obra, Transporte)",
            "4. Análisis de Precios Unitarios (APU)",
            "5. Presupuesto Referencial / Oferta",
            "6. Cronograma Valorado y Curva S",
            "7. Fórmula Polinómica y Planillas",
            "8. Índices INEC (IPCO / IPC)",
        ]
        assert "IPCO" in ventana.accion_importar_ipco.text()
        assert "IPCO" in ventana.accion_plantilla_ipco.text()
    finally:
        motor.dispose()
