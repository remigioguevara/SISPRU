---
proyecto: SISPRU
tipo: plan_evolucion
fecha: 2026-12-05
version: 1
alcance: ingeniería general (civil, eléctrica, telecom), experiencia tipo IDE y servidor MCP
---

# Plan de evolución: ingeniería general, UX de IDE y MCP

## 0. Punto de partida

SISPRU funciona para obra civil con 150 pruebas en verde. Este plan lo lleva a tres
frentes que no son deuda técnica sino **alcance de producto**:

1. Servir a ingeniería en general, con énfasis en obra civil, electricidad y
   telecomunicaciones.
2. Que el flujo se sienta como un IDE: obvio, sin pasos ocultos.
3. Exponer el sistema como servidor MCP para que un agente consulte y ejecute.

El icono ya se rediseñó (insignia naranja con edificio, rayo y ondas; carpeta y
entorno diferenciados). Lámina en `docs/diseno/iconos_sispru.png`.

---

## 1. Frente E — Ingeniería general

### E1. Disciplina jerárquica como dato de primer nivel

- `Disciplina` con `padre_id`: `ELECTRICA` → `ELECTRICA.DISTRIBUCION`,
  `ELECTRICA.INSTALACIONES_INTERIORES`, `ELECTRICA.PUESTA_A_TIERRA`; igual para
  civil y telecom. Semilla de 12 nodos.
- Tabla `apu_disciplina` (muchos a muchos): un rubro se etiqueta en una o varias
  rutas. **Sin etiqueta, el rubro es común** y se ofrece a todas.
- Visibilidad por profundidad: al filtrar por una ruta se ven los rubros de esa
  ruta, sus ancestros y sus descendientes; nunca los de una especialidad hermana.
- `Proyecto.disciplina` guarda la ruta elegida.
- Migración Alembic `0003` (aditiva e idempotente).

**Aceptación en datos e interfaz (cumplida)**: un pozo de revisión etiquetado en
`CIVIL`, `ELECTRICA` y `TELECOM` aparece en las tres disciplinas y en sus
especialidades, definido una sola vez; el proyecto guarda su ruta y la biblioteca
filtra por ella.

### E2. Catálogos y plantillas por especialidad

- La plantilla de cuatro hojas incluye la columna opcional `Disciplinas`
  (`CIVIL;ELECTRICA`), validada contra las 12 rutas y aplicada al APU importado.
- El diálogo «Insertar rubro desde Base Maestra» filtra por la disciplina del
  proyecto.
- Semillas cargadas desde `recursos/semillas/`: 10 rubros civiles, 10 eléctricos,
  10 de telecom y 5 comunes (pozo, desalojo, excavación, transporte, limpieza).

### E3. Unidades y validaciones por disciplina

- Catálogo de unidades coherentes por disciplina en `src/nucleo/disciplinas.py`.
- `validar_unidad()` advierte al guardar («kg en un rubro de fibra»), sin bloquear
  ni modificar datos.
- **Aceptación cumplida**: el aviso aparece en el mensaje de guardado.

### E4. Reportes por disciplina

- El PDF de presupuesto incluye **Disciplina** y la norma aplicable (NEC,
  NEC-SE-EL / ARCONEL, ARCOTEL / NEC).
- **Aceptación cumplida**: PDF válido con la línea de disciplina; sin disciplina,
  la salida no cambia.

**Riesgo principal**: convertir esto en un ERP. Se limita a catálogo, unidades y
plantillas; nada de cálculos eléctricos especializados (caída de tensión, curvas
de fusión) en esta etapa.

---

## 2. Frente U — Experiencia tipo IDE

### U1. Árbol del proyecto como columna vertebral

**Diferido por decisión** (cierre del 2026-12-05): reestructura el diseño de la
ventana; se retoma cuando el uso real muestre fricción, no por completar la lista.

### U2. Panel de propiedades contextual

**Diferido por decisión**, junto con U1.

### U3. Paleta de comandos (`Ctrl+K`)

**Completada.** Filtra por palabras y devuelve el comando elegido; incluye
guardar, importar, semillas, portabilidad, exportaciones, ayuda y navegación a las
8 pestañas.

### U4. Validación en línea y barra de estado

**Completada.** La barra muestra proyecto · disciplina y estado de guardado. Las
celdas inválidas (cantidad o tarifa) se pintan en rojo con el motivo en el
tooltip, sin diálogo modal y sin bloquear la edición.

### U5. Asistente de proyecto nuevo

**Completada.** Tres pasos: datos → disciplina → vacío o semillas. No escribe en
la base hasta aceptar y rechaza identificadores repetidos; disponible en el menú
Archivo y en la paleta.

**Aceptación del frente**: un usuario nuevo crea un proyecto eléctrico con 5 rubros
y exporta el PDF sin abrir la ayuda.

---

## 3. Frente M — Servidor MCP

### M1. MCP de solo lectura (primero)

Objetivo: que un agente **consulte** sin poder romper nada.

Herramientas:

| Herramienta | Devuelve |
|---|---|
| `listar_proyectos` | id, nombre, disciplina, total |
| `resumen_proyecto` | totales, capítulos, rubros, planillas |
| `listar_rubros` | código, descripción, unidad, cantidad, PU |
| `consultar_apu` | componentes y precio unitario |
| `cronograma` | actividades, fechas, ruta crítica |
| `formula_polinomica` | términos y coeficientes |
| `planillas` | números, montos y estado |

Recursos: `sispru://proyecto/{id}/presupuesto` en JSON.

Implementación: paquete `src/mcp_sispru/` con el SDK oficial `mcp` (stdio), sin red
y sin Git. Toda consulta abre sesión de solo lectura.

### M2. MCP de escritura con confirmación

Herramientas: `crear_proyecto`, `importar_plantilla`, `guardar_presupuesto`,
`exportar_reporte`, `exportar_proyecto`.

Reglas de seguridad:

1. Cada escritura exige `confirmar: true` y un `motivo`.
2. Respaldo de base antes de la primera escritura de la sesión.
3. Registro de auditoría en `datos/mcp_auditoria.log` (herramienta, argumentos,
   resultado, fecha).
4. Prohibido por diseño: Git, borrar proyectos, modificar la base fuera de los
   repositorios.

### M3. Integración con el agente

- Configuración `mcpServers` con el ejecutable del entorno oficial.
- El agente decide con las herramientas de lectura y ejecuta con las de escritura
  tras confirmación explícita del usuario.
- **Aceptación**: «crea un proyecto eléctrico con estos cinco rubros y expórtalo»
  se ejecuta desde el agente, con auditoría y respaldo.

---

## 4. Orden recomendado

| Sesión | Frente | Por qué |
|---|---|---|
| 1 | **M1** (MCP lectura) | Valor inmediato, riesgo cero, sin tocar el modelo |
| 2 | **E1 + E2** (disciplina y plantillas) | Habilita el discurso multi-disciplina |
| 3 | **M2** (MCP escritura) | Ya con disciplina en el modelo |
| 4 | **U3 + U4** (paleta y validación) | Amigabilidad real |
| 5 | **U1 + U2 + U5** | Reestructura visual, al final |

La regla es la misma del cierre: primero lo que no puede dañar datos, después lo
que cambia el modelo, y al final lo visual.

---

## 5. Riesgos

| Riesgo | Mitigación |
|---|---|
| El alcance multi-disciplina crece sin límite | Catálogo, unidades y plantillas; cálculos especializados quedan fuera |
| El SDK `mcp` añade dependencia | Es el estándar del protocolo; se fija versión y se aísla en `src/mcp_sispru/` |
| Un agente escribe datos por error | Lectura primero, confirmación explícita, respaldo y auditoría |
| La UX tipo IDE reescribe la interfaz | Se hace por capas (paleta, panel, árbol) con pruebas de UI en cada paso |

## 6. Definición de avance

Cada frente se considera listo cuando tiene **prueba de aceptación con cifras**, no
solo captura de pantalla. El MCP se prueba contra una base temporal, nunca contra
la del usuario.
