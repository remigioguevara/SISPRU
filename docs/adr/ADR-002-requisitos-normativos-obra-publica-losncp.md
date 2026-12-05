---
proyecto: SISPRU
tipo: adr
numero: 002
estado: Aprobado
fecha: 2026-12-05
decisores: [Usuario, Agente]
fuentes_normativas:
  - LOSNCP (reformada al 30-03-2026, incl. R.O. Supl. 68 de 26-06-2025)
  - RGLOSNCP (Decreto Ejecutivo No. 193, R.O. Noveno Supl. No. 153 de 28-10-2025)
subagente_origen: compras_publicas (AGENTE_CP, solo lectura)
---

# ADR-002: Requisitos Normativos Vigentes (LOSNCP / RGLOSNCP 2025–2026) para Modernización de Obra Pública en SISPRU

## 1. Contexto y Planteamiento del Problema

La implementación inicial de **SISPRU** (Fases 0 a 10) alcanzó paridad funcional integral con **el sistema legado v2.0.1.0**, un software diseñado alrededor de **2010**. Entre 2010 y 2026 la legislación ecuatoriana de contratación pública sufrió reformas profundas —en particular la reforma a la **LOSNCP** (R.O. Suplemento 68 de 26 de junio de 2025 y actualización al 30 de marzo de 2026) y el nuevo **RGLOSNCP** (Decreto Ejecutivo N.º 193, R.O. Noveno Suplemento N.º 153 de 28 de octubre de 2025)—.

Mediante consulta en modo solo lectura al subagente **`compras_publicas` (`AGENTE_CP`)**, se auditaron los textos oficiales vigentes en Markdown para identificar las brechas legales exactas entre el motor actual de SISPRU y la normativa aplicable a proyectos de **obra pública**.

---

## 2. Hallazgos Normativos Verificados y Decisiones de Diseño

### 2.1 Procedimientos de Obra, Umbrales, CPC y Desagregación Tecnológica
- **Base legal verificada**:
  - **LOSNCP Arts. 50, 51 y 52**: derogados por Ley publicada en R.O. Suplemento 68 de 26-06-2025 (desaparecen Cotización, Menor Cuantía y Contratación Preferente del esquema 2010).
  - **LOSNCP Art. 52.1 (Ínfima Cuantía)**: aplica a bienes, servicios u **obras cuya cuantía sea igual o inferior a USD \$10.000** (tope fijo, reemplaza el antiguo coeficiente del PIE).
  - **LOSNCP Art. 49 (Redistribución en licitación de obras)**: control de adjudicación previa hasta recepción provisional.
  - **LOSNCP Art. 71 (Desagregación Tecnológica en obras)**: obligatoria en licitaciones de obra cuyo presupuesto referencial sea **igual o superior a USD \$1.000.000,00**; exige además la selección del **código CPC** por el área requirente.
- **Decisión en SISPRU**:
  - Añadir a `Proyecto` los campos: `codigo_cpc`, `tipo_procedimiento` (Ínfima Cuantía $\le$ \$10.000 / Licitación / Régimen Especial / Obra Privada), `requiere_desagregacion_tecnologica` (alerta automática si Presupuesto Referencial $\ge$ \$1.000.000) y `porcentaje_vae_meta`.

### 2.2 Fórmula Polinómica, Cuadrilla Tipo y Base de Reajuste ($P_0$)
- **Base legal verificada**:
  - **LOSNCP Arts. 82–84** y **RGLOSNCP Art. 382**: contratos de ejecución de obras a precios unitarios se sujetan obligatoriamente a reajuste (no aplica a contratos integrales por precio fijo, Art. 84; el derecho al reajuste es renunciable si consta en los documentos, Art. 386).
  - **RGLOSNCP Art. 382**:
    - Fórmula general: $P_r = P_0 \left(p_1 \frac{B_1}{B_0} + p_2 \frac{C_1}{C_0} + \dots + p_n \frac{Z_1}{Z_0} + p_x \frac{X_1}{X_0}\right)$, con coeficientes al **milésimo** y $\sum p_i = 1.000$.
    - **Índices base ($B_0, C_0 \dots Z_0, X_0$)**: vigentes **30 días antes de la fecha de cierre de presentación de ofertas** (fecha contractual).
    - **Índices de pago ($B_1, C_1 \dots Z_1, X_1$)**: vigentes a la **fecha de pago del anticipo o de las planillas**.
    - **Cuadrilla Tipo ($B_0, B_1$)**: sueldos y salarios mínimos por ley o acuerdo ministerial más remuneraciones adicionales y obligaciones patronales de aplicación general, **exceptuando utilidades de empresa, viáticos, subsidios y beneficios de orden social**.
  - **RGLOSNCP Arts. 382, 388 y 389 (Invariante crítico de $P_0$)**:
    - $P_0$ es el valor del anticipo o de la planilla calculada a precios unitarios contractuales **descontada la parte proporcional del anticipo**, de haberlo pagado.
    - Valor de reajuste: $R = P_r - P_0$.
- **Decisión en SISPRU**:
  - **Corregir `calcular_planilla` en `src/nucleo/reajuste.py`**: calcular explícitamente $P_0 = \text{Subtotal\_Planilla} - \text{Amortización\_Anticipo}$ antes de aplicar $(F_r - 1)$, y soportar además el **reajuste independiente del anticipo** en su fecha de pago.
  - Añadir a `FormulaPolinomica` las fechas normativas (`fecha_cierre_oferta`, `fecha_base_b0 = fecha_cierre_oferta - 30 días`) y la bandera `renuncia_reajuste`.

### 2.3 Reajuste Provisional vs. Definitivo y Control de Mora contra Cronograma
- **Base legal verificada**:
  - **RGLOSNCP Art. 384 (Aplicación provisional)**: el reajuste se efectúa mensualmente de forma **provisional** con los índices disponibles a la fecha de presentación de la planilla.
  - **RGLOSNCP Art. 386 (Liquidación definitiva)**: una vez publicados los índices definitivos del INEC, se realiza la **liquidación y pago final** considerando las fechas efectivas de pago en la cuenta del contratista.
  - **RGLOSNCP Arts. 385 y 390 (Mora del contratista y grado de cumplimiento)**:
    - Comparar avance ejecutado por período contra los valores parciales programados en el **último cronograma aprobado**.
    - **Mora imputable al contratista**: el reajuste se calcula únicamente con los índices del período en que **debió ejecutar** según cronograma vigente (nunca con índices posteriores).
    - **Retraso no imputable al contratista**: se reajusta con los índices del mes de liquidación y pago.
    - **Mora de la entidad en el pago**: se reajusta hasta la fecha efectiva de pago (sin intereses).
- **Decisión en SISPRU**:
  - Modelar en `Planilla` el estado (`PROVISIONAL` / `DEFINITIVA`), la referencia a `planilla_provisional_id` para reliquidación de diferencias, la `fecha_pago_efectiva` y el **selector de régimen de mora** validado automáticamente contra `Cronograma` aprobado.

### 2.4 Variaciones de Obra (Diferencia de Cantidades, Órdenes de Trabajo y Complementarios)
- **Base legal verificada**:
  - **LOSNCP Art. 88 (Diferencia en cantidades de obra)**: pago directo sin contrato complementario hasta el **5 %** del valor del contrato principal.
  - **LOSNCP Art. 89 (Órdenes de trabajo — rubros nuevos)**: hasta el **2 %** del valor del contrato principal bajo modalidad costo más porcentaje.
  - **RGLOSNCP Art. 387 (Contratos complementarios)**: suma total de contratos complementarios hasta el **8 %** del valor del contrato principal (deben incluir su propia fórmula de reajuste).
  - **LOSNCP Art. 87 (Tope acumulado de obra)**: la suma total de **contratos complementarios + órdenes de trabajo + diferencia en cantidades** en obras no excederá del **15 %** del contrato principal (excepcionalmente hasta 35 % solo con informe favorable previo de la CGE en los supuestos legales aplicables).
- **Decisión en SISPRU**:
  - Añadir un panel de **Control Legal de Variaciones de Obra** por proyecto que clasifique cada ítem ejecutado/modificado (`CONTRACTUAL`, `DIFERENCIA_CANTIDAD`, `ORDEN_TRABAJO`, `COMPLEMENTARIO`) y muestre barras/alertas en vivo frente a los topes **5 %**, **2 %**, **8 %** y **15 %** acumulado.

### 2.5 Multas durante la Ejecución Contractual
- **Base legal verificada**:
  - **RGLOSNCP Art. 375**: en retrasos injustificados, la multa diaria corresponde al **1 × 1.000 (0.1 %) de la valoración de la obligación incumplida** (no del monto total del contrato).
- **Decisión en SISPRU**:
  - Reemplazar el campo de multa únicamente manual en `ModuloReajusteWidget` por una **calculadora auditable de multas**: `dias_retraso × tasa_diaria (default 0.001) × monto_obligacion_incumplida`, manteniendo la opción de ajuste manual justificado.

---

## 3. Brechas Externas Detectadas (Insumos No Presentes en `AGENTE_CP`)

Conforme al protocolo de no invención de datos, se deja constancia explícita de que los siguientes 3 insumos específicos de obra civil **no constan en los `.md` actuales de `AGENTE_CP`** y deberán incorporarse como **tablas configurables / importables** en SISPRU:
1. **Tabla Salarial CGE / MDT vigente** (SBU anual y Estructuras Ocupacionales E2, D2, C2, etc.) para el cálculo paramétrico de Salario Real en `modulo_auxiliares.py`.
2. **Series mensuales actuales del IPCO del INEC** (importador directo de las planillas `.xlsx`/`.csv` oficiales del INEC para continuar/empalmar la serie histórica de `Indices.pro`).
3. **Normativa Secundaria SERCOP sobre detalle de VAE y desagregación tecnológica** (Resolución R.E.-SERCOP-2023-0134 y reformas vigentes).

---

## 4. Plan de Implementación Propuesto (Fase 11 — Adecuación Normativa 2026)

1. **Fase 11A (Motor Puro `src/nucleo/`)**: corregir $P_0$ neto de anticipo en `reajuste.py`, agregar reajuste de anticipo, reliquidación provisional → definitiva, control de mora contra cronograma, calculadora de multas (1 × 1.000 sobre obligación incumplida) y validador de topes 5 % / 2 % / 8 % / 15 %.
2. **Fase 11B (Datos y Catálogos `src/datos/`)**: añadir campos normativos en `Proyecto`/`FormulaPolinomica`/`Planilla`, tabla de parámetros laborales anuales (SBU / IESS / CGE) e importador de IPCO INEC actual (`.xlsx`/`.csv`).
3. **Fase 11C (Interfaz Qt6 y Reportes `src/ui/` y `src/reportes/`)**: exponer alertas normativas en Proyectos, Auxiliares (SBU/CGE), Reajuste/Planillas y reportes PDF/Excel con trazabilidad legal.

---

## 5. Módulos y Archivos Afectados (cuando se apruebe la Fase 11)

- `src/nucleo/reajuste.py`, `src/nucleo/apu.py`
- `src/datos/modelos.py`, `src/datos/repositorios.py`, `src/datos/importador_excel.py`
- `src/ui/modulos/modulo_proyectos.py`, `modulo_auxiliares.py`, `modulo_reajuste.py`, `modulo_indices.py`
- `pruebas/test_fase11_normativa_losncp.py`
