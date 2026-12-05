# AGENTS.md — Manifiesto Canónico de `SISPRU` (SISPRU)

> **Propósito**: Definir las reglas inviolables, arquitectura, estándares de ingeniería y protocolo de trabajo para la modernización *clean-room* de **un sistema legado de presupuestos de obra** (análisis de precios unitarios, cronogramas, fórmulas polinómicas y planillas) en Python 3.11 + PySide6 (Qt6) + SQLite/SQLAlchemy 2.0.

---

## REGLAS MADRES INSALVABLES (Nivel 1 — Inviolables)

1. **PROHIBIDO EJECUTAR COMMITS O OPERACIONES GIT QUE ALTEREN EL HISTORIAL**:
   - El agente **NUNCA** ejecuta `git commit`, `git push`, `git tag`, `git merge`, `git rebase`, `git reset`.
   - Ante `GENERA COMMIT` / `REDACTA COMMIT`, el agente solo redacta el mensaje propuesto.
2. **CERO ACCESO A GITHUB O SERVICIOS EN LA NUBE**:
   - El agente **NO** accede a repositorios remotos, APIs de GitHub, tokens, PRs, issues ni sincronizaciones externas.
3. **INGENIERÍA CLEAN-ROOM**:
   - Toda migración desde archivos legados `.ipu`, `.ipe` y `.pro` se realiza exclusivamente en modo **solo lectura** de datos abiertos y metadatos públicos. Queda terminantemente prohibido intervenir, emular o eludir mecanismos de licenciamiento/DRM externos.

---

## Identidad del Proyecto

- **Nombre del Proyecto**: `SISPRU` (Sistema de Presupuestos y Precios Unitarios — **SISPRU**)
- **Ubicación**: `C:\Proyectos\SISPRU`
- **Entorno Virtual Oficial**: `C:\entornos\SISPRU` (**Python 3.11.9**, 64-bit)
- **Intérprete Oficial**: `C:\entornos\SISPRU\Scripts\python.exe`
- **GUI**: **PySide6 (Qt6)** con flujo híbrido `.ui` (Qt Designer) + controladores Python.
- **Persistencia**: **SQLite 3 + SQLAlchemy 2.0 + Alembic** (con soporte de importación desde archivos legados Access `.ipu`, `.ipe` y `.pro` mediante `access-parser`).
- **Reportes y Gráficos**: `ReportLab` (PDF), `openpyxl` (Excel `.xlsx`), `Matplotlib` (`FigureCanvasQTAgg`).

---

## Estructura del Repositorio

```text
C:\Proyectos\SISPRU\
├── AGENTS.md                   # Este manifiesto canónico
├── README.md
├── PENDIENTES_USUARIO.md       # Pasos que requieren demostración del usuario
├── requirements.txt            # Dependencias congeladas de C:\entornos\SISPRU
├── verificar.ps1               # Compilación + pruebas + arranque, en un comando
├── alembic.ini
├── alembic\                    # Revisión base y migraciones versionadas
├── iconos\                     # Almacén propio de iconos (aplicación, carpeta y entorno)
│   ├── sispru.ico / dir_sispru.ico / sispru_entorno.ico
│   ├── generar_icono.py
│   └── configurar_iconos_y_accesos.ps1
├── recursos\                   # Plantillas de reportes configurables
│   └── plantillas\             # membrete.json / estilos_excel.json (+ ejemplos)
├── .agents\
│   ├── rules\                  # Reglas operativas atómicas (00..50)
│   └── skills\                 # Procedimientos documentales y de auditoría
├── docs\
│   ├── adr\                    # Registros de decisiones arquitectónicas (ADR-NNN)
│   ├── analisis\               # Análisis técnico y de capacidades
│   ├── transiciones\           # Handovers técnicos por sesión
│   └── plan_deudas_tecnicas.md, plan_de_cierre.md
├── src\
│   ├── aplicacion.py           # Punto de entrada principal (QMainWindow)
│   ├── datos\                  # Modelos, repositorios, migrador, portabilidad
│   ├── nucleo\                 # Motor de cálculo puro (APU, Presupuesto, Cronograma, Reajuste)
│   ├── ui\                     # Archivos .ui (Qt Designer) y widgets/controladores PySide6
│   └── reportes\               # Generadores PDF (ReportLab), Excel (openpyxl) y membretes
└── pruebas\                    # Pruebas unitarias (pytest) y de interfaz (pytest-qt)
```

---

## Reglas Operativas

Consultar siempre los archivos atómicos en `.agents/rules/`:
- `00-prioridad-y-alcance.md` — Jerarquía normativa y Scope Lock.
- `10-codigo-python.md` — Estilo Python 3.11 en español, cohesión y tipado.
- `20-interfaz-pyside6.md` — Flujo híbrido `.ui`, invariantes Qt6/C++ y `QThread`.
- `30-datos-presupuestos.md` — Precisión financiera (`Decimal`), integridad SQLite y migración `.ipu`/`.ipe`/`.pro`.
- `40-prohibiciones.md` — Lista negativa de acciones prohibidas.
- `50-sesion-documentacion.md` — Protocolo de apertura, cierre, `_contx.md`, ADRs y transiciones.

---

## Subagentes Externos de Apoyo (Estrictamente Solo Lectura)

Consultar el catálogo y protocolo en `.agents/skills/subagentes_solo_lectura.md`. Todos operan **exclusivamente en modo solo lectura** (prohibido escribir fuera de `C:\Proyectos\SISPRU`):
- **Compras Públicas (`AGENTE_CP`)**: `D:\Mi unidad\DIC-2025, ING. REMIGIO G` (LOSNCP, RGLOSNCP, CPC v2.1, Umbrales, Clasificador Presupuestario y Formatos 2026).
- **Gestión Integral de Información (`RSA-Metodologias`)**: `C:\Proyectos\RSA-Metodologias\RSA-Metodologias` (Exocortex, ADRs, `_contx.md` y transiciones técnicas).
- **Asesor Jurídico (`agente-juridico-ucuenca`)**: `E:\Mi unidad\Agentes\agente-juridico-ucuenca` (criterios jurídicos, ejecución contractual y plazos).
- **Redacción Técnica (`redaccion`)**: `E:\Mi unidad\Agentes\redaccion` (modos editoriales para informes, manuales y reportes).
- **Conversión y Formatos (`RSA-DocToMD`)**: `E:\Mi unidad\Agentes\conversión MD` (higiene UTF-8 español y referencia de plantillas `.docx`/`.xlsx`).

---

## Compatibilidad Multi-Agente (DeepSeek)

- Para sesiones operadas desde **DeepSeek (V3 / R1, vía IDE/CLI o Web/Chat)**, consultar [`DEEPSEEK.md`](DEEPSEEK.md), que actúa como adaptador oficial sin duplicar este manifiesto y define el protocolo de arranque, guardrails sin disco y transferencia de estado (`docs/transiciones/`) entre Antigravity y DeepSeek.
