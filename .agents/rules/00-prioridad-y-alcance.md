---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/00-prioridad-y-alcance.md
temas: [jerarquia_normativa, precedencia, scope_lock, vigencia, desempate]
origen: AGENTS.md
---

# 00 — Prioridad, Alcance y Jerarquía Normativa

> **Propósito**: Establecer qué fuente manda cuando dos instrucciones se contradicen y delimitar el alcance territorial del agente en cada sesión.

## 1. Jerarquía de Precedencia (de mayor a menor autoridad)

| Nivel | Fuente | Naturaleza |
|:---:|:---|:---|
| **1** | **Reglas Madres** — [`AGENTS.md`](../../AGENTS.md) | Inviolables. Solo el usuario puede modificarlas. |
| **2** | [`AGENTS.md`](../../AGENTS.md) | Manifiesto canónico del repositorio. |
| **3** | **`.agents/rules/`** | Capa normativa operativa. |
| **4** | **`.agents/skills/`** | Procedimientos de producción documental y auditoría. |
| **5** | **`_contx.md`** del módulo intervenido | Memoria técnica específica del módulo (`<modulo>_contx.md` junto al script). |
| **6** | **Código y estado real en disco** | Fuente de verdad de último recurso si 1–5 no lo contradicen. |

**Regla de desempate**: ante contradicción, manda el nivel numéricamente menor y el agente **debe reportar la discrepancia** en el chat; nunca resolverla en silencio.

## 2. Alcance Territorial (Scope Lock)

1. El directorio de trabajo principal es `C:\Proyectos\SISPRU`.
2. Las bases legadas de referencia (`.ipu`, `.ipe`, `.pro`) se abren **estrictamente en modo solo lectura**; nunca se modifican los originales.
3. No se escriben archivos fuera del proyecto ni se instalan paquetes en el Python global; toda dependencia vive en `C:\entornos\SISPRU` y queda registrada en `requirements.txt`.
