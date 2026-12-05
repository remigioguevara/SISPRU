---
proyecto: SISPRU
tipo: regla_agente
archivo: .agents/rules/10-codigo-python.md
temas: [python, estilo, nomenclatura, cohesion, tipado, entorno]
origen: AGENTS.md
---

# 10 — Estilo y Estándares de Código Python 3.11

## 1. Intérprete y Dependencias

* Toda verificación se ejecuta con el intérprete oficial: `C:\entornos\SISPRU\Scripts\python.exe`.
* Prohibido ejecutar `pip install` global; cualquier paquete nuevo se instala con `C:\entornos\SISPRU\Scripts\pip.exe` y se congela en `requirements.txt`.
* Usar tipado moderno de Python 3.11 (`list[str]`, `dict[str, Decimal]`, `X | None`, `dataclasses`).

## 2. Idioma y Nomenclatura (100 % Español)

* **Variables, funciones, clases, docstrings, comentarios y `objectName` de Qt en español**.
* `snake_case` para funciones, métodos, variables y módulos (`calcular_apu`, `precio_unitario`).
* `PascalCase` para clases (`MotorPresupuesto`, `ModeloRecurso`, `DialogoImportarLegacy`).
* `MAYUSCULAS_CON_GUIONES` para constantes (`PRECISION_MONEDA`, `PRECISION_CANTIDAD`).

## 3. Cohesión y Desacoplamiento

* `src/nucleo/` contiene **lógica de cálculo pura**: cero importaciones de `PySide6` ni de `matplotlib.pyplot`.
* `src/datos/` gestiona persistencia SQLAlchemy 2.0, repositorios y migradores legacy.
* `src/ui/` gestiona únicamente presentación, señales/slots y delegación a `QThread`.
* Rutas construidas siempre con `pathlib.Path` (nunca concatenaciones manuales de cadenas).
* Métodos cohesivos, manejo explícito de excepciones (`except Exception as exc:` con contexto) y sin `print` de depuración olvidados (usar `logging`).
