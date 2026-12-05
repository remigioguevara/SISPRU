---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/50-sesion-documentacion.md
temas: [protocolo_sesion, skills, adr, transiciones, contexto]
origen: AGENTS.md
---

# 50 — Protocolo de Sesión y Documentación Obligatoria

## 1. Artefactos Documentales Canónicos

| Artefacto | Ubicación | Nomenclatura |
|:---|:---|:---|
| Contexto técnico de módulo | Junto al script | `<nombre_sin_extension>_contx.md` |
| Decisión arquitectónica (ADR) | `docs/adr/` | `ADR-NNN-titulo-corto-en-espanol.md` |
| Transición técnica (Handover) | `docs/transiciones/` | `transicion_YYYYMMDD_HHMM.md` |

## 2. Cierre de Sesión

1. Actualizar o generar `<modulo>_contx.md` junto a los módulos nuevos o modificados.
2. Registrar decisiones arquitectónicas en `docs/adr/ADR-NNN-*.md`.
3. Generar la transición técnica en `docs/transiciones/transicion_YYYYMMDD_HHMM.md` cuando se cierre un hito.
4. Entregar resumen claro con estado real de verificación (`pytest` / `C:\entornos\SISPRU\Scripts\python.exe`).
