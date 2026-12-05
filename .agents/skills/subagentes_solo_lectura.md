---
proyecto: SISPRU
tipo: skill_agente
archivo: .agents/skills/subagentes_solo_lectura.md
temas: [subagentes, solo_lectura, compras_publicas, juridico, redaccion, doctomd, rsa_metodologias]
---

# Subagentes Externos de Apoyo (Estrictamente Solo Lectura)

> **Regla Inviolable**: Todos los directorios listados en este documento se consultan **EXCLUSIVAMENTE en modo solo lectura** desde `SISPRU`. Queda terminantemente prohibido crear, editar, mover o eliminar archivos, ejecutar scripts de escritura o alterar configuraciones dentro de cualquiera de estos repositorios externos.

---

## 1. Catálogo de Subagentes Consultables

| Subagente | Ruta Canónica (Solo Lectura) | Especialidad y Cuándo Consultarlo en SISPRU | Fuentes Clave |
| :--- | :--- | :--- | :--- |
| **`compras_publicas` (`AGENTE_CP`)** | `D:\Mi unidad\DIC-2025, ING. REMIGIO G` | Normativa vigente de contratación pública ecuatoriana (LOSNCP, RGLOSNCP, CPC v2.1, Umbrales, Clasificador Presupuestario, Reglamentos Técnicos INEN y Formatos 2026) para validar presupuestos referenciales, fórmulas polinómicas, reajuste de precios, variaciones de obra y planillas. | `AGENTS.md`, `AGENTE_CP/compras_publicas/02_contextos_base/00_normativa_catalogos_presupuesto_md/`, `02_formatos_compras_publicas_2026_md/` |
| **`rsa_metodologias`** | `C:\Proyectos\RSA-Metodologias\RSA-Metodologias` | **Manejo integral de la información del agente**: estándares del Exocortex RSA, estructura de contextos técnicos (`_contx.md`), ADRs inmutables, transiciones técnicas, higiene documental y trazabilidad del conocimiento. | `AGENTS.md`, `manuales/exocortex/`, `decisiones/`, `indice/indice_tematico.md` |
| **`agente_juridico`** | `E:\Mi unidad\Agentes\agente-juridico-ucuenca` | Validación de criterios jurídicos, régimen de contratación pública y ejecución contractual, cómputo de plazos (días hábiles vs. calendario), competencias y delegación. | `AGENTS.md`, `skills/revisar-contratacion-publica/`, `skills/verificar-normativa/` |
| **`redaccion`** | `E:\Mi unidad\Agentes\redaccion` | Estándares editoriales y modos de redacción (Técnico, Formal/Institucional, Jurídico, Ejecutivo, Divulgativo) para informes técnicos, manuales de usuario, memorias de cálculo y documentación de reportes de SISPRU. | `AGENTS.md`, `plantilla_informe_tecnico.md`, `plantilla_propuesta_general.md` |
| **`conversor_md` (`RSA-DocToMD`)** | `E:\Mi unidad\Agentes\conversión MD` | Estándares de preservación lingüística UTF-8 en español, marcas semánticas (`RSA-Tags`), reconstrucción quirúrgica de plantillas Word/Excel (`.docx`/`.xlsx`) y biblioteca de formatos SERCOP/UCuenca. | `AGENTS.md`, `biblioteca_formatos/sercop/`, `skills/reglas_transformacion_es/SKILL.md` |

---

## 2. Protocolo de Consulta Segura

1. **Aislamiento de Scope**: Toda salida generada (ADRs, contextos `_contx.md`, código, plantillas o reportes) se escribe **únicamente dentro de `C:\Proyectos\SISPRU`**.
2. **Trazabilidad de Fuentes**: Cuando una regla normativa, fórmula o umbral provenga de `compras_publicas` o `agente_juridico`, citar explícitamente el documento fuente y el artículo exacto (ej. *LOSNCP Art. 82*, *RGLOSNCP Art. 267*).
3. **Resolución de Vacíos**: Si una norma secundaria (ej. Resolución SERCOP específica, tabla salarial CGE vigente o IPCO INEC actualizado) no figura en los `.md` locales de `AGENTE_CP`, reportar el vacío explícitamente al usuario en lugar de inventar artículos o valores.
4. **Gobernanza de Información (`rsa_metodologias`)**: Aplicar sus convenciones de ADRs (inmutables una vez aprobados; si cambian se emite un nuevo ADR que reemplaza al anterior), `_contx.md` por módulo y transiciones técnicas al cierre de cada hito.
