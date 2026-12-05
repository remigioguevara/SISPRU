# SISPRU (`SISPRU`)

Sistema moderno de **Presupuestos de Obra, Análisis de Precios Unitarios (APU), Cronogramas y Fórmulas Polinómicas**, construido en **Python 3.11 + PySide6 (Qt6) + SQLite/SQLAlchemy 2.0**, con migración *clean-room* de archivos legados (`.ipu`, `.ipe`, `.pro`).

## Estado Actual

- **8 pestañas**: Proyectos, Catálogo Maestro de Precios, Cálculos Auxiliares, APU, Presupuesto, Cronograma y Curva S, Fórmula Polinómica y Planillas, e Índices INEC.
- **Persistencia**: SQLite con SQLAlchemy 2.0, migraciones versionadas con **Alembic**, copias de seguridad automáticas y guardado por diferencia que no destruye datos vinculados.
- **Precisión**: aritmética `Decimal` de extremo a extremo; el motor rechaza magnitudes que la base no puede representar con exactitud.
- **Reportes**: PDF (ReportLab) con hoja membretada opcional, ajuste de texto y numeración; Excel (openpyxl) con decimales exactos y encabezado de impresión.
- **Plantillas**: `recursos/plantillas/` permite configurar membrete, firmas y tema Excel sin tocar código.
- **Importación**: plantilla de cuatro hojas con validación por columna, errores por fila y modo estricto.
- **Portabilidad**: un proyecto completo se exporta e importa en un archivo `.sispru` con validación de versión.
- **Pruebas**: 150 casos automatizados con `pytest`, más `verificar.ps1` para la comprobación previa a la entrega.

## Pendientes de tu lado

Los pasos que requieren tu demostración (logo, recorrido de aceptación, restauración de respaldo, revisión del manual, commit e etiqueta) están en
[`PENDIENTES_USUARIO.md`](PENDIENTES_USUARIO.md). `verificar.ps1` recuerda al final cuántos quedan abiertos.

Para operar el sistema sin asistencia: [`docs/manual_operacion.md`](docs/manual_operacion.md).

## Entorno de Desarrollo

- **Intérprete oficial**: `C:\entornos\SISPRU\Scripts\python.exe` (Python 3.11.9)
- **Pruebas**: `C:\entornos\SISPRU\Scripts\pytest.exe`
- **Gobernanza y reglas**: Ver `AGENTS.md` y `.agents/rules/`.
