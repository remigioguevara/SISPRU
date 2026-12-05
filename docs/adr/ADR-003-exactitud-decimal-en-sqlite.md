---
proyecto: SISPRU
tipo: adr
numero: 003
estado: Aprobado
fecha: 2026-12-05
decisores: [Agente, Usuario]
---

# ADR-003: Exactitud decimal en SQLite

## 1. Contexto y Planteamiento del Problema

SISPRU exige aritmética decimal exacta: `Decimal` en todo `src/nucleo/` y columnas
`Numeric(18, 6)` en el esquema. La aritmética del motor es exacta, pero la
persistencia no lo es del todo, y esto se comprobó en ejecución:

```text
original: 123456789012.123456
leído   : 123456789012.123459   (no idéntico)
```

**Causa**: SQLite no tiene tipo decimal nativo. SQLAlchemy liga el `Decimal` como
`float` de 64 bits y lo reconstruye con la escala declarada. Un `float64` solo
representa exactamente enteros hasta 2⁵³ ≈ 9,007 × 10¹⁵; con seis decimales, el
margen real de exactitud es mucho menor.

**Cálculo del límite**: el espaciado entre dos `float64` consecutivos en el rango
[2³², 2³³) es 2⁻²⁰ ≈ 9,54 × 10⁻⁷, menor que 10⁻⁶, por lo que los seis decimales
siguen siendo distinguibles. En [2³³, 2³⁴) el espaciado pasa a 1,9 × 10⁻⁶ y el
último decimal ya no está garantizado. Por tanto el límite seguro es **2³³ ≈
8,59 × 10⁹**, no el 9,007 × 10⁹ que se usaba (que solo vale para valores enteros).

## 2. Opciones consideradas

### A) Mantener `NUMERIC` y acotar el rango con validación (elegida)

El tipo `DecimalExacto` cuantiza a seis decimales al guardar y rechaza magnitudes
superiores al límite con error explícito, en lugar de almacenar una cifra distinta.

- **Ventajas**: sin migración de esquema; orden numérico y comparaciones SQL
  siguen funcionando; el fallo pasa de silencioso a ruidoso dentro del rango
  afectado; cambios confinados a un tipo.
- **Inconvenientes**: la exactitud no es total, solo garantizada por debajo de
  8 × 10⁹ con seis decimales.

### B) Almacenar los decimales como `TEXT` (rechazada por ahora)

`TypeDecorator` con `impl = String` y conversión a/from texto.

- **Ventajas**: exactitud total, sin límite de magnitud.
- **Inconvenientes**: SQLite aplica afinidad `NUMERIC` a las columnas existentes y
  convierte el texto numérico a `REAL` igualmente, así que **no basta con cambiar
  el tipo**: hay que reconstruir las ~25 tablas (crear nueva, copiar, borrar,
  renombrar) sobre la base real del usuario. Además las comparaciones y `ORDER BY`
  pasarían a ser lexicográficas para esas columnas. El riesgo de una migración así
  no se justifica por un caso de uso que hoy no se da.

## 3. Decisión

Se adopta **A**, con estos elementos:

1. `DecimalExacto` cuantiza en el enlace (`process_bind_param`) y en la lectura
   (`process_result_value`) a la escala declarada, con `ROUND_HALF_UP`.
2. `LIMITE_DECIMAL_EXACTO = 8 × 10⁹` (por debajo de 2³³). Un valor mayor lanza
   `ValueError` explicativo en lugar de guardarse alterado.
3. Los tres tipos monetarios (`TIPO_MONEDA`, `TIPO_CANTIDAD`, `TIPO_COEFICIENTE`)
   usan este tipo.

## 4. Consecuencias

- **Positivas**: no hay migración de esquema; los datos existentes se siguen
  leyendo; el usuario nunca recibe en silencio una cifra distinta de la que
  introdujo; el límite está documentado y probado.
- **Negativas**: sigue siendo una solución parcial frente a B.
- **Disparador para revisar esta decisión**: que un proyecto real supere los
  8 × 10⁹ USD, o que se necesite más de seis decimales en importes. En ese caso se
  retomará B con una migración de reconstrucción de tablas, respaldo previo y
  verificación de conteos.

## 5. Módulos afectados

- `src/datos/modelos.py`: `DecimalExacto` y `LIMITE_DECIMAL_EXACTO`.
- `pruebas/test_precision_decimal.py`: cuantización, límite y viaje por SQLite.
