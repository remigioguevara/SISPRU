"""Pruebas automatizadas de la interfaz PySide6 (Qt6) con pytest-qt."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos


def test_ventana_principal_y_cinco_modulos(qtbot, tmp_path: Path) -> None:
    """Verifica carga .ui de VentanaPrincipalSispru y cálculo vivo en los 5 módulos."""
    motor = inicializar_base_datos(tmp_path / "ui_prueba.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        assert ventana.pestanas.count() == 8

        # 1. APU: ejemplo inicial debe dar 84.00 USD (CD 70.00 + 20% indirectos)
        assert ventana.mod_apu.ultimo_resultado is not None
        assert ventana.mod_apu.ultimo_resultado.costo_directo == Decimal("70.0000")
        assert ventana.mod_apu.ultimo_resultado.precio_unitario == Decimal("84.00")

        # 2. Presupuesto: al agregar un rubro debe incrementar el subtotal
        total_antes = ventana.mod_presupuesto.ultimo_resultado.total_general  # type: ignore[union-attr]
        ventana.mod_presupuesto.btn_agregar_rubro.click()
        total_despues = ventana.mod_presupuesto.ultimo_resultado.total_general  # type: ignore[union-attr]
        assert total_despues > total_antes

        # 3. Cronograma y Curva S: acumulado final exacto al 100 %
        res_cron = ventana.mod_cronograma.ultimo_resultado
        assert res_cron is not None
        assert res_cron.monto_total_programado == Decimal("90000.00")
        assert res_cron.periodos[-1].porcentaje_acumulado == Decimal("100.0000")
        assert res_cron.ruta_critica
        assert "Ruta crítica" in ventana.mod_cronograma.lbl_resumen.text()

        # 4. Fórmula Polinómica y Reajuste: suma = 1.000 y Fr > 1.0
        res_reaj = ventana.mod_reajuste.ultimo_reajuste
        assert res_reaj is not None
        assert res_reaj.factor_reajuste > Decimal("1.000000")
        assert res_reaj.monto_reajuste > Decimal("0.00")

        # 5. Índices INEC: catálogo inicial vacío pero listo y señal cerrado operativa
        assert ventana.mod_indices.tabla_catalogo.rowCount() == 0
        with qtbot.waitSignal(ventana.mod_indices.cerrado, timeout=1000):
            ventana.mod_indices.close()
    finally:
        motor.dispose()


def test_menus_y_centro_ayuda_contextual(qtbot, tmp_path: Path) -> None:
    """Verifica que las acciones de Archivo, Reportes y Ayuda estén vivas y abran el manual."""
    motor = inicializar_base_datos(tmp_path / "ui_ayuda.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        acciones = [
            ventana.accion_importar,
            ventana.accion_salir,
            ventana.accion_manual,
            ventana.accion_acerca,
            ventana.accion_apu_pdf,
            ventana.accion_apu_excel,
            ventana.accion_pres_pdf,
            ventana.accion_pres_excel,
            ventana.accion_cron_pdf,
            ventana.accion_cron_excel,
        ]
        assert all(a is not None and a.parent() is ventana for a in acciones)

        # Posicionar en pestaña 6 (Cronograma, índice 5) y disparar Ayuda -> Manual de Usuario
        ventana.pestanas.setCurrentIndex(5)
        ventana.accion_manual.trigger()

        dialogo = ventana._dialogo_ayuda
        assert dialogo is not None
        assert dialogo.isVisible()
        assert dialogo.arbol_temas.isVisible()
        assert dialogo.visor_contenido.isVisible()
        assert "Curva S" in dialogo.visor_contenido.toPlainText()

        # Verificar buscador del Centro de Ayuda
        dialogo.entrada_buscar.setText("transporte")
        assert "Transporte" in dialogo.visor_contenido.toPlainText() or dialogo.arbol_temas.topLevelItemCount() > 0
        dialogo.close()
    finally:
        motor.dispose()
