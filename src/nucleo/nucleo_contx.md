---
proyecto: SISPRU
tipo: contexto_tecnico
archivo: src/nucleo/
temas: [apu, cuadros_auxiliares, presupuesto, cronograma, curva_s, formula_polinomica, planillas, decimal]
generado: 2026-12-04
---
# `src/nucleo/` — Contexto Técnico del Motor de Cálculo Puro

> Biblioteca matemática y financiera 100 % desacoplada de Qt para APU, Presupuestos, Cronogramas Valorados y Fórmulas Polinómicas (SERCOP/INEC).

**Ruta**: `src/nucleo/`  
**Lenguaje**: Python 3.11 | **Dependencias**: solo biblioteca estándar (`decimal`, `dataclasses`, `datetime`)

## Flujo de Cálculo

```mermaid
flowchart LR
    AUX["Cuadros Auxiliares\n(EQ, MO, TR)"] --> APU["apu.py\nPrecio Unitario"]
    APU --> PRES["presupuesto.py\nÁrbol + Desglose Recursos"]
    PRES --> CRON["cronograma.py\nGantt + Valorado + Curva S"]
    PRES --> REAJ["reajuste.py\nFórmula Polinómica + Planillas"]
```

## Módulos Clave

| Módulo | Funciones Principales | Invariantes |
| :--- | :--- | :--- |
| `apu.py` | `calcular_auxiliar_equipo`, `calcular_auxiliar_mano_obra`, `calcular_auxiliar_transporte`, `calcular_apu`, `resolver_apu_con_subanalisis` | 100 % `Decimal`, `ROUND_HALF_UP`, modos `DIRECTO`/`FACTOR`/`HORARIO`, detección de ciclos en `SUB`. |
| `presupuesto.py` | `calcular_presupuesto`, `calcular_desglose_recursos` | Suma recursiva exacta de capítulos/subcapítulos; desglose suma 100 % de incidencia. |
| `cronograma.py` | `CalendarioLaboral`, `programar_actividades`, `calcular_cronograma_valorado`, `calcular_uso_recursos_por_periodo` | Detección de ciclos (Kahn); residuo de redondeo absorbido en último período activo (cuadre 100 %). |
| `reajuste.py` | `calcular_coeficientes_polinomica`, `calcular_cuadrilla_tipo`, `calcular_reajuste_precios`, `calcular_planilla`, `calcular_planilla_normativa`, `calcular_reajuste_anticipo`, `calcular_reliquidacion_reajuste`, `evaluar_reajuste_con_mora`, `calcular_multa_contractual`, `evaluar_variaciones_obra`, `evaluar_procedimiento_obra`, `calcular_fecha_base_b0` | $\sum B_i = 1.000$ y $\sum c_k = 1.000$ exactos; $P_0$ neto de anticipo (RGLOSNCP Arts. 382/388/389); fecha base $B_0$ (-30 días); mora contra cronograma (Arts. 385/390); multas 1×1.000 sobre obligación incumplida (Art. 375); topes 5 %/2 %/8 %/15 % (LOSNCP Arts. 87-89). |

## Checklist de Regresión
- [ ] Cero importaciones de `PySide6` o `matplotlib` en `src/nucleo/`.
- [ ] `pytest pruebas/test_nucleo_calculo.py pruebas/test_fase11_normativa_losncp.py` aprueba 100 % de los casos.

## Actualización 2026-12-05

- `apu.py`: `calcular_precio_unitario()` es la **única** fuente del precio unitario
  (APU y Presupuesto la comparten); elimina el doble redondeo.
- `etiquetas.py`: etiquetas descriptivas de los grupos (`EQ` → «Equipo») para
  pantallas y reportes. Los códigos siguen siendo la identidad persistida.
- `jerarquia.py`: `recorrer_capitulos()` en preorden, usado por PDF y Excel.
- `cronograma.py`: ruta crítica con holgura por actividad (`ActividadProgramada.
  holgura_dias`, `.es_critica`, `ResultadoCronograma.ruta_critica`), calculada
  sobre las fechas ya programadas, sin modificarlas. El uso de recursos cuadra
  exacto por recurso.
- `pruebas/test_cronograma_dorado.py`: cinco escenarios congelados como contrato.
