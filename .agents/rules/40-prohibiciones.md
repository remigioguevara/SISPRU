---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/40-prohibiciones.md
temas: [reglas_madres, prohibiciones, limites_de_autoridad]
origen: AGENTS.md
---

# 40 — Prohibiciones Absolutas y Límites de Autoridad

## 1. Reglas Madres (Nivel 1 — Inviolables)

* **Prohibido ejecutar operaciones Git que alteren historial**: `git commit`, `git push`, `git tag`, `git merge`, `git rebase`, `git reset`.
* **Prohibido acceder a GitHub o servicios remotos**: sin APIs, tokens, PRs ni enlaces a repositorios remotos.
* **Prohibido eludir o intervenir DRM/HASP**: toda migración desde el sistema legado es estrictamente *clean-room* sobre datos y metadatos abiertos.

## 2. Prohibiciones de Ingeniería

* No instalar paquetes en el Python global; usar únicamente `C:\entornos\SISPRU\Scripts\pip.exe`.
* No usar `float` binario en cálculos monetarios de `src/nucleo/` (usar `Decimal`).
* No renombrar `objectName` de archivos `.ui` en producción sin actualizar controladores y notificar.
* No borrar archivos de código existentes sin autorización (mover a `obsoletos/` si corresponde).
* No afirmar que un módulo funciona sin haberlo verificado con `C:\entornos\SISPRU\Scripts\python.exe` o `pytest`.
