---
proyecto: SISPRU
tipo: adr
numero: 001
estado: Aprobado
fecha: 2026-12-04
decisores: [Usuario, Agente]
---

# ADR-001: Arquitectura de Datos, Precisión Financiera y Estrategia de Migración Legacy

## 1. Contexto y Planteamiento del Problema

**El sistema legado (versión 2.0.1.0)** almacena su información en bases Microsoft Access legadas:
- `.pro` (índice de precios y base de proyecto): formato Microsoft Jet `.mdb` abierto.
- `.ipu` / `.ipe` (por ejemplo `TemplateBase.ipu` y `TemplateProyecto.ipe`): formato Microsoft ACE `.accdb` con cifrado a nivel de base de datos, dependiente del proveedor OLEDB de 32 bits (`Microsoft.ACE.OLEDB.12.0`).

Para migrar la plataforma a **Python 3.11 (64-bit) + PySide6 (Qt6)** de forma portable, moderna y sin dependencias de drivers de Microsoft Office de 32 bits, se requiere definir el motor de persistencia, el manejo de precisión numérica y la estrategia *clean-room* de migración de datos.

## 2. Decisión Tomada

1. **Motor de Persistencia**: **SQLite 3** administrado con **SQLAlchemy 2.0** y migraciones **Alembic**, activando `PRAGMA foreign_keys = ON` y `PRAGMA journal_mode = WAL` en cada conexión.
2. **Precisión Financiera Exacta**: Todas las columnas monetarias, rendimientos, tarifas, cantidades, porcentajes de indirectos y coeficientes polinómicos se modelan con `Numeric(18, 6)` en SQL y `decimal.Decimal` en Python (nunca `float` binario).
3. **Modelo de Dominio Normalizado en 5 Bloques** (`src/datos/modelos.py`), derivado fielmente de los `DataSet`s públicos del sistema legado y las tablas de `Indices.pro`:
   - **Índices INEC**: `VersionIndices`, `IndicePrecio`, `ValorIndicePrecio`.
   - **Bases de Precios y APU**: `BasePrecios`, `InstanciaPrecio`, `Categoria`, `Recurso`, `PrecioRecurso`, `AnalisisPrecioUnitario`, `ComponenteApu`, `AuxiliarEquipo`, `AuxiliarManoObra`, `AdicionalManoObra`, `AuxiliarTransporte`.
   - **Proyectos y Presupuestos**: `Proyecto`, `CapituloPresupuesto`, `ItemPresupuesto`.
   - **Cronograma**: `Cronograma`, `ActividadCronograma`, `EnlaceActividad`, `DetallePeriodoCronograma`, `DiaNoLaborable`.
   - **Fórmulas Polinómicas y Planillas**: `TerminoPolinomico`, `FormulaPolinomica`, `CuadrillaTipo`, `IncidenciaRecurso`, `Planilla`, `ItemPlanilla`, `DescuentoPlanilla`.
4. **Estrategia de Migración Legacy (*Clean-Room*)**:
   - Lectura directa y en solo lectura de bases abiertas `.pro` (Jet `.mdb`) mediante `access-parser` (puro Python, 64-bit, sin Office).
   - Para archivos `.ipu`/`.ipe` cifrados, **no se elude ni rompe ningún cifrado ni DRM**; se proveerán importadores abiertos (Excel `.xlsx` / CSV y bases Access sin cifrar).

## 3. Justificación Técnica

- **Portabilidad total**: Cada base o proyecto puede distribuirse como un único archivo `.sqlite` / `.ipr`, con transacciones ACID y copias de seguridad inmediatas.
- **Escalabilidad transparente**: SQLAlchemy 2.0 permite migrar a PostgreSQL en el futuro cambiando únicamente la URL de conexión.
- **Exactitud contable**: `Decimal` elimina errores de redondeo binario críticos en APU, presupuestos y verificación de $\sum B_i = 1$ en fórmulas polinómicas.
- **Alternativas descartadas**:
  - *ODBC / `pyodbc` + ACE*: descartado como requisito obligatorio porque el equipo solo posee driver Access de 32 bits y falla en entornos Python de 64 bits.
  - *DuckDB / JSON plano*: descartados por carecer de integridad referencial transaccional nativa tan madura como SQLite + SQLAlchemy para edición interactiva en Qt.

## 4. Consecuencias e Impacto

- **Positivas**: Cero dependencias de Microsoft Office, integridad referencial estricta, importación inmediata de los 253 índices y 25 759 valores históricos de `Indices.pro`.
- **Riesgos / Trade-offs**: Las bases `.ipu`/`.ipe` protegidas por contraseña requerirán exportación previa a Excel/CSV desde el sistema legado o archivos desbloqueados por el usuario.

## 5. Módulos y Archivos Afectados

- `src/datos/conexion.py`: Fábrica de motores SQLite con `PRAGMA foreign_keys = ON`.
- `src/datos/modelos.py`: Esquema ORM SQLAlchemy 2.0 completo.
- `src/datos/migrador_legacy.py`: Importador solo lectura de `Indices.pro` y de la base de proyecto `.pro` hacia SQLite.
- `pruebas/test_datos_y_migrador.py`: Pruebas de integridad y conteo de registros migrados.
