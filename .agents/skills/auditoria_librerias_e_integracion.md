# Skill: Auditoría de Librerías e Integración en `src/aplicacion.py`

> **Regla Madre**: Operación estrictamente local. Prohibido ejecutar commits o interactuar con GitHub.

## Procedimiento al Modificar `src/nucleo/` o `src/datos/`
1. Mapear todos los llamadores en `src/ui/` y `src/reportes/`.
2. Diseñar retrocompatibilidad mediante parámetros opcionales siempre que sea posible.
3. Notificar explícitamente el impacto al usuario y registrar cualquier deuda en el `_contx.md` de los módulos afectados.
4. Integrar nuevos módulos UI como `QWidget` puros con señal `cerrado` dentro de `src/aplicacion.py` solo tras superar pruebas unitarias en `pruebas/`.
