# Recursos de prueba

## `Indices.pro`

Base Microsoft Access (Jet `.mdb`, 1 052 672 bytes) con el catálogo histórico de
índices de precios del sistema legado: **253 índices y 25 759 valores mensuales**.

- **Uso**: `pruebas/test_datos_y_migrador.py` la migra a SQLite y comprueba el
  conteo exacto y la idempotencia de una segunda pasada.
- **Modo de acceso**: solo lectura, mediante `access-parser`. La prueba nunca
  escribe en el archivo original.
- **Decisión sobre su versionado (2026-12-05)**: se mantiene **dentro del
  repositorio**. Motivos: es un fixture de 1 MB, pequeña para un binario de
  pruebas, y elimina la dependencia de una carpeta temporal externa que hacía
  que la prueba se omitiera en otras máquinas. Si en el futuro el repositorio
  crece con más binarios, el criterio a aplicar es moverlos a un artefacto
  aparte y descargarlos en la preparación de pruebas.
- **Procedencia**: copia del archivo de instalación del sistema legado,
  utilizada únicamente como dato de entrada para validar la migración
  *clean-room*.
