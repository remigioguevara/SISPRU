---
proyecto: SISPRU
tipo: plan_cierre
fecha: 2026-12-05
version: 1
alcance: cierre funcional, de calidad, documental y operativo de SISPRU
---

# Plan de Cierre — SISPRU

## 0. Punto de partida (evidencia, no narración)

| Comprobación | Resultado |
|---|---|
| `pytest -q` | **135 passed**, sin omitidas |
| `verificar.ps1` | compilación + pruebas + arranque, salida 0 |
| Pestañas | 8 |
| Plan v3 de deudas | 8 fases completadas |
| Esquema | Alembic en `0002`, `VERSION_ESQUEMA = 2` |

El proyecto **funciona y está verificado**. El cierre no es "arreglar lo roto",
sino terminar lo pendiente, demostrar el flujo completo y dejar la documentación
que permita operarlo sin mí.

## 0.bis Reparto: qué implemento yo y qué necesita tu demostración

El cierre se divide en dos canales para no bloquear lo que puedo avanzar solo.

### Canal A — implementable por el agente, sin tu intervención

| ID | Tarea | Se verifica con |
|---|---|---|
| PC-01 | Varias planillas por proyecto (selector y creación) | Pruebas de dos planillas independientes |
| PC-03 | División de `modulo_presupuesto.py` | Pruebas de UI existentes sin cambios |
| PC-04 | Aviso al importar el formato antiguo | Prueba de importación con aviso |
| PC-05 | Prueba de aceptación de extremo a extremo | Una prueba que compara cifras |
| PC-06 | Restauración de respaldo en base temporal | Prueba de respaldo y restauración |
| PC-07 | Huecos de pruebas (subanálisis, mora, anticipo) | Casos con valores esperados |
| PC-08 | Manual de operación (borrador) | Revisión de contenido por ti (BU-04) |
| PC-09 | Consolidación documental y ADR-004 | Revisión de coherencia |

### Canal B — requiere tu demostración

Estos pasos están en [`PENDIENTES_USUARIO.md`](../PENDIENTES_USUARIO.md), que
`verificar.ps1` recuerda al terminar:

| ID | Paso | Por qué tú |
|---|---|---|
| BU-01 | Membrete con tu logo real | Juicio visual e impresión |
| BU-02 | Recorrido de aceptación con tu base | Valida el flujo real |
| BU-03 | Restaurar un respaldo | Procedimiento sobre datos reales |
| BU-04 | Revisar el manual | Legibilidad sin conocimiento previo |
| BU-05 | Commit y etiqueta | Regla del proyecto: yo no toco Git |
| BU-06 | Decidir retiro del formato antiguo | Decisión de compatibilidad |

**Regla de avance**: el canal A se ejecuta completo; el cierre formal se declara
solo cuando el canal B está marcado en `PENDIENTES_USUARIO.md`.

## 1. Qué entra y qué no

**Entra**: los cuatro pendientes registrados, una prueba de aceptación de extremo
a extremo, la verificación de restauración de respaldos, la consolidación
documental y el acta de entrega.

**No entra**: firma electrónica, multiusuario con PostgreSQL, internacionalización
ni rediseño visual. Son decisiones de producto, no cierre técnico.

---

## 2. Inventario de pendientes

| ID | Pendiente | Impacto | Tamaño | Riesgo |
|---|---|---|---|---|
| PC-01 | Varias planillas por proyecto (selector y creación) | Alto: planillas mensuales son el uso real | M | Medio |
| PC-02 | Verificación visual del membrete con logo real | Medio: lo que se entrega a la entidad | S | Bajo |
| PC-03 | Dividir `modulo_presupuesto.py` (521 líneas) | Bajo: mantenimiento | M | Medio (refactor UI) |
| PC-04 | Retirar el formato antiguo de importación | Bajo: deuda de compatibilidad | S | Bajo |
| PC-05 | Prueba de aceptación de extremo a extremo | Alto: demuestra el sistema completo | M | Bajo |
| PC-06 | Verificar restauración de un respaldo | Alto: la copia sirve si se puede restaurar | S | Bajo |
| PC-07 | Cubrir módulos sin pruebas (`resolver_apu_con_subanalisis`, mora, anticipo) | Medio | M | Bajo |
| PC-08 | Documentación de operación y entrega | Alto: operar sin el agente | M | Bajo |
| PC-09 | Consolidación de ADR y `_contx.md` | Medio | S | Bajo |
| PC-10 | Acta de cierre y checklist de aceptación | Alto: cierre formal | S | Bajo |

---

## 3. Fases del cierre

### Fase C1 — Cierre funcional (PC-01, PC-02, PC-03, PC-04)

**PC-01 Varias planillas.** El modelo y el repositorio ya reciben el número; falta
la interfaz.

1. Selector de planilla (número) y botón «Nueva planilla» en el módulo de reajuste.
2. Guardar y cargar por número; el `Ctrl+S` guarda la planilla activa.
3. Al cambiar de proyecto, cargar la última planilla usada.

*Aceptación*: crear planilla 2, guardar, reiniciar y recuperar ambas con sus ítems
y descuentos independientes. La unicidad `(proyecto, número)` ya está en la base.

**PC-02 Verificación visual.** Copiar `membrete.ejemplo.json` a `membrete.json` con
un logo de prueba, generar los tres PDF y **renderizar la primera página a imagen**
para revisar que la banda no se solape y que el logo no deforme. Ajustar márgenes
si hace falta y dejar la configuración de ejemplo restaurada al terminar.

*Aceptación*: imagen revisada y, si hubo ajuste, prueba que fije la geometría.

**PC-03 División del módulo.** Extraer la construcción del árbol y el desglose a
piezas separadas sin cambiar comportamiento. Solo se hace si PC-01 y PC-02 están
cerradas y con pruebas verdes.

*Aceptación*: las pruebas de UI de la fase 8 siguen pasando sin modificarlas.

**PC-04 Retiro del formato antiguo.** Añadir aviso explícito al importar archivos
sin hoja `Instrucciones`, indicando que el formato se retirará, y fijar fecha. No
se elimina todavía el código.

*Aceptación*: importar el formato viejo funciona y muestra el aviso.

### Fase C2 — Calidad y evidencias (PC-05, PC-06, PC-07)

**PC-05 Aceptación de extremo a extremo.** Una sola prueba que recorra: crear
proyecto → importar plantilla → APU → presupuesto → cronograma → fórmula →
planilla → exportar PDF y Excel → exportar `.sispru` → importar en base limpia →
comparar cifras clave.

*Aceptación*: la prueba pasa y compara totales, no solo que no falle.

**PC-06 Restauración de respaldo.** Tomar un respaldo, modificar la base,
restaurar y comprobar que el dato vuelve. Documentar el procedimiento en el manual.

*Aceptación*: restauración verificada con suma de control o conteo de filas.

**PC-07 Cobertura de huecos.** Añadir pruebas de:
- `resolver_apu_con_subanalisis` (recursión y ciclos).
- `calcular_reajuste_anticipo` con renuncia.
- Causas `MORA_ENTIDAD` y `NINGUNA` en la evaluación de mora.
- Desglose con ítems sin APU.

*Aceptación*: cada caso con su aserción de valor, no solo de tipo.

### Fase C3 — Documentación (PC-08, PC-09)

**PC-08 Manual de operación** (`docs/manual_operacion.md`): instalación, arranque,
flujo de trabajo por pestañas, plantillas de reportes, respaldos y restauración,
solución de problemas frecuentes.

**PC-09 Consolidación**: revisar `README.md`, `AGENTS.md`, los tres ADR y los
`_contx.md` para que describan el estado real (8 pestañas, 135+ pruebas, Alembic
`0002`, plantillas y portabilidad). Añadir ADR-004 del formato `.sispru`.

*Aceptación*: ningún documento menciona cifras o rutas que ya no existan; un
lector nuevo puede arrancar el sistema con el manual.

### Fase C4 — Entrega (PC-10)

1. **Snapshot de entrega**: copia de `datos/sispru.sqlite`, carpeta de respaldos,
   un `.sispru` de ejemplo y la plantilla de importación.
2. **Checklist de aceptación** (sección 6) revisado punto por punto contigo.
3. **Etiqueta de versión**: redacto el mensaje y el comando sugerido; **tú**
   ejecutas `git commit` y `git tag` (yo no toco Git por regla del proyecto).
4. **Acta de cierre** en `docs/transiciones/` con limitaciones conocidas.

---

## 4. Protocolo de Cero Daño (idéntico al plan anterior)

1. Respaldo de base antes de tocar persistencia.
2. `.bak` del archivo a modificar, con reversión escrita.
3. Cambio compatible por defecto (lo nuevo detrás de configuración o de un número
   de planilla existente).
4. Prueba que falla antes y pasa después.
5. `verificar.ps1` completo.
6. Registro en transición; si algo falla, restaurar `.bak` y respaldo.

Regla confirmada tras dos incidentes: **las reescrituras de archivos de texto se
hacen con el editor, nunca con la terminal**.

---

## 5. Calendario sugerido

| Sesión | Contenido | Resultado |
|---|---|---|
| 1 | PC-01 y PC-02 | Planillas múltiples y reportes revisados visualmente |
| 2 | PC-05 y PC-06 | Flujo completo demostrado y respaldo restaurado |
| 3 | PC-07 y PC-03 | Huecos cubiertos y módulo dividido |
| 4 | PC-08, PC-09 y PC-04 | Manual, documentos coherentes y aviso de formato |
| 5 | PC-10 | Entrega formal y acta |

Son cinco sesiones. Si el tiempo aprieta, el orden de sacrificio es: PC-03
(cosmético), luego PC-04 (compatibilidad), nunca PC-05, PC-06 ni PC-08.

---

## 6. Checklist de aceptación final

- [ ] `pytest -q` en verde, sin omitidas nuevas.
- [ ] `verificar.ps1` devuelve 0.
- [ ] Flujo de extremo a extremo demostrado con cifras comparadas.
- [ ] Respaldo restaurado y verificado.
- [ ] Membrete revisado visualmente con logo.
- [ ] Planillas múltiples guardadas y recuperadas.
- [ ] Manual de operación disponible y probado por ti.
- [ ] Documentos sin referencias obsoletas.
- [ ] Limitaciones conocidas escritas en el acta.
- [ ] Commit y etiqueta de versión creados **por ti**.

---

## 7. Riesgos del cierre

| Riesgo | Mitigación |
|---|---|
| PC-01 toca guardado de planillas ya probado | Reutiliza el repositorio actual; número como parámetro; pruebas de dos planillas |
| PC-03 es un refactor de UI sin cambio funcional | Se hace al final y sin modificar pruebas existentes |
| PC-02 depende de un logo que aún no existe | Se usa un logo de prueba; si no hay, se valida solo la geometría |
| Retirar el formato antiguo rompe archivos del usuario | Solo se avisa; el retiro real queda para una versión posterior |

---

## 8. Definición de cierre

El proyecto se considera cerrado cuando el checklist de la sección 6 está
completo, el acta está escrita y tú has creado el commit y la etiqueta. A partir de
ahí, cualquier trabajo es evolución, no deuda.

---

## 9. Estado de ejecución

| ID | Estado | Evidencia |
|---|---|---|
| PC-05 Aceptación E2E | **Completada** | Prueba que compara cifras entre etapas |
| PC-06 Restauración de respaldo | **Completada** | Respaldo → modificación → restauración verificada |
| PC-01 Varias planillas | **Completada** | Selector, nueva planilla y guardado por número; dos planillas independientes probadas |
| PC-02 Membrete con logo real | Pendiente (canal B) | BU-01 |
| PC-03 División de módulo | **Completada** | Vistas extraídas a `presupuesto_vistas.py`; 150 pruebas sin cambios |
| PC-04 Aviso de formato antiguo | **Completada** | Importa con aviso de retiro; prueba incluida |
| PC-07 Huecos de pruebas | **Completada** | 10 casos sintéticos: subanálisis, ciclo, renuncia, mora y desglose sin APU |
| PC-08 Manual de operación | **Borrador entregado** | `docs/manual_operacion.md`; falta tu revisión (BU-04) |
| PC-09 Consolidación documental | **Completada** | ADR-004, `AGENTS.md`, cuatro `_contx` y análisis §11 |
| PC-10 Entrega | Pendiente | — |

Detalle de la sesión: `docs/transiciones/transicion_20261205_0929.md`.

### Hallazgo de la sesión

La prueba de aceptación descubrió que `cargar_cronograma_de_bd` devolvía el costo
**unitario** del rubro en lugar del costo de la actividad. Corregido a
`cantidad × costo_directo`. Sin la prueba de extremo a extremo, la exportación
`.sispru` habría viajado con montos de cronograma incorrectos.
