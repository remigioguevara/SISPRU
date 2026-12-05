---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/30-datos-presupuestos.md
temas: [datos, sqlite, sqlalchemy, decimal, migracion_legacy, ipu, ipe, pro]
origen: AGENTS.md
---

# 30 — Contratos de Datos, Precisión Financiera y Migración Legacy

## 1. Precisión Numérica en Costos y Cantidades

* Todo cálculo monetario, rendimiento, tarifa, porcentaje de indirectos y coeficiente polinómico usa **`decimal.Decimal`** (nunca `float` binario en el motor financiero).
* El redondeo se aplica únicamente donde la norma de presupuestación lo exige (`ROUND_HALF_UP`), preservando precisión configurable (por defecto 4–6 decimales en rendimientos/unitarios y 2 decimales en subtotales/totales).

## 2. Esquema SQLite + SQLAlchemy 2.0

* Activar siempre `PRAGMA foreign_keys = ON` en cada conexión SQLite.
* Versionar cambios de esquema con **Alembic** una vez estabilizado el modelo v1.
* Mantener trazabilidad de origen legacy (`codigo_legacy`, `origen_archivo`) en las tablas migradas para permitir validación cruzada exacta contra el sistema legado v2.0.1.0.

## 3. Lectura de Archivos Legacy (`.ipu`, `.ipe`, `.pro`)

* Los archivos Access del sistema legado se abren **únicamente en modo solo lectura** mediante `access-parser` (sin modificar el archivo original ni depender de drivers de Office).
* Todo error o registro inconsistente encontrado en una base legacy se reporta en un **informe de migración** estructurado en lugar de fallar silenciosamente.
