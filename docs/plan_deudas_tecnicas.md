---
proyecto: SISPRU
tipo: plan_tecnico
fecha: 2026-12-05
version: 3
alcance: deudas técnicas ordenadas por riesgo, con protocolo de cero daño
---

# Plan de Deudas Técnicas — SISPRU (v3, ordenado por riesgo)

## 0. Principio rector

> Ningún cambio entra sin red. Primero se protege lo que existe; después se
> añade lo nuevo; al final se corrige lo que calcula.

Este plan invierte el orden de la v2 a propósito. Las deudas se ordenan por
**riesgo de daño**, no por importancia funcional: el membrete es más visible, pero
tocar el motor de cronograma puede cambiar cifras que ya usaste en un trámite.

---

## 1. Protocolo de Cero Daño (PCD)

Se aplica a **cada tarea**, sin excepción.

| Paso | Acción | Comando o criterio |
|---|---|---|
| 1 | Respaldo de la base antes de tocar nada | `respaldar_base_datos('datos/sispru.sqlite')` (ya existe y rota 5) |
| 2 | Copia del archivo a modificar | `archivo.py` → `archivo.py.bak_AAAAMMDD` (una por tarea) |
| 3 | Cambio **compatible por defecto** | Si falta la configuración nueva, el comportamiento es el actual |
| 4 | Prueba que falla antes y pasa después | Sin prueba no hay cierre |
| 5 | Suite completa | `pytest -q` en verde, sin omitidas nuevas |
| 6 | Reversión documentada | Restaurar el `.bak` y el respaldo; comando escrito en la transición |

**Reglas adicionales de seguridad**:

- Nada de `DROP`, `DELETE` masivo ni migraciones destructivas. Los cambios de
  esquema son **solo aditivos** (columnas y tablas nuevas), como hasta ahora.
- Los cambios de cálculo se hacen con **pruebas doradas**: primero se capturan
  las salidas actuales de casos representativos; después del cambio, la
  diferencia debe ser exactamente la buscada y ninguna otra.
- Ninguna función nueva se conecta a la interfaz hasta estar probada por debajo.
- No ejecuto operaciones de Git. Antes de cada fase conviene que hagas un commit
  tú; puedo redactarte el mensaje.

---

## 2. Orden recomendado (riesgo creciente)

| Fase | Contenido | Riesgo | Por qué en esta posición |
|---|---|---|---|
| **F0** | Blindaje: respaldo antes de importar (DT-12) + `verificar.ps1` (DT-11) | Mínimo | No cambia comportamiento; solo protege |
| **F1** | Datos de ejemplo que no se guardan (DT-02) | Bajo | Media sesión; evita cifras ficticias en la base |
| **F2** | Membrete PDF (DT-03) + tema Excel (DT-04) | Bajo | Aditivo: si no hay configuración, todo sigue como hoy |
| **F3** | Plantilla e importador validado (DT-05) | Medio | Toca la puerta de entrada de datos; se hace con modo compatible y errores por fila |
| **F4** | Persistencia de planillas (DT-01) | Medio-alto | Añade guardado nuevo; se apoya en el patrón de sincronización ya probado |
| **F5** | Cronograma: FF/SF y uso de recursos (DT-06, DT-07) | Alto | Cambia cálculos existentes: exige pruebas doradas |
| **F6** | Infraestructura y mantenimiento (DT-08, DT-09, DT-10) | Medio | Refactor y migraciones: se hace cuando todo lo demás está estable |
| **F7** | Portabilidad del proyecto (DT-13) | Bajo | Función nueva, aislada del flujo actual |

---

## 3. Detalle por fase, con su red de seguridad

### F0 — Blindaje (media sesión, riesgo mínimo)

1. **DT-12**: respaldo automático antes de cualquier importación (Excel o `.pro`),
   no solo al abrir la aplicación. Reutiliza `respaldar_base_datos`.
2. **DT-11**: `verificar.ps1` que ejecuta compilación, `pytest -q` y arranque
   *offscreen*, y resume el resultado en una línea.

**Puede romper**: nada funcional; como mucho, el script de verificación.
**Red**: el respaldo ya es una copia, y el script no modifica archivos.
**Aceptación**: importar un archivo deja un respaldo nuevo antes de escribir;
`verificar.ps1` devuelve 0.

### F1 — Datos de ejemplo (media sesión, riesgo bajo)

Extender a APU y presupuesto la bandera que ya funciona en cronograma y fórmula.
`Ctrl+S` sin editar no escribe datos ficticios; un botón explícito permite
cargarlos si se quieren usar como punto de partida.

**Puede romper**: guardados que hoy persisten el ejemplo.
**Red**: prueba de ambos caminos (sin editar / editando) y comportamiento
explícito en la barra de estado.
**Aceptación**: base limpia tras `Ctrl+S` sin tocar nada.

### F2 — Membrete y tema de reportes (una sesión, riesgo bajo)

- `recursos/plantillas/membrete.json` + `src/reportes/membrete.py`.
- `recursos/plantillas/estilos_excel.json` + `src/reportes/plantilla_excel.py`.
- Los generadores aceptan `membrete=None`; **sin JSON, salida idéntica a la actual**.

**Puede romper**: maquetación de PDF/Excel si el membrete ocupa espacio de tabla.
**Red**: parámetro opcional, reserva a la salida actual y pruebas de ambos modos;
las pruebas existentes de reportes siguen sin configuración.
**Aceptación**: con membretes, los tres PDF muestran logo y firmas; sin membretes,
las 90 pruebas actuales siguen igual.

### F3 — Plantilla e importador (una sesión, riesgo medio)

Plantilla de cuatro hojas (Instrucciones, Presupuesto, APU, Listas), lectura por
**nombre** de columna, validación de versión, errores por fila y modo estricto.

**Puede romper**: importaciones de archivos que hoy entran (formato viejo).
**Red**: el importador **sigue aceptando el formato anterior** y avisa de que se
migre a la plantilla nueva; el modo tolerante reproduce el comportamiento actual.
**Aceptación**: plantilla oficial con 0 rechazos, columnas reordenadas sin efecto,
columna faltante con error claro, y un archivo del formato viejo que sigue
importándose.

### F4 — Planillas persistentes (una o dos sesiones, riesgo medio-alto)

Repositorio con sincronización por diferencia, botón Guardar y recarga al cambiar
de proyecto.

**Puede romper**: datos de planillas si el guardado borrara y recreara.
**Red**: se usa el mismo patrón que ya salvó al presupuesto y al cronograma
(actualizar en sitio, borrar solo lo retirado); respaldo previo; prueba de
"guardar dos veces no duplica ni pierde".
**Aceptación**: planilla idéntica tras cerrar y reabrir, con `id` estable.

### F5 — Cronograma (dos sesiones, riesgo alto)

1. **Pruebas doradas primero**: capturar fechas, duración y montos de al menos
   seis escenarios actuales en un archivo de referencia.
2. Completar FF/SF con **aviso** cuando el enlace no se cumple, sin mover fechas
   en silencio.
3. Ruta crítica como **cálculo adicional** (no altera las fechas ya calculadas).
4. Corregir el cuadre de recursos por período.

**Puede romper**: cifras de cronogramas ya emitidos.
**Red**: las pruebas doradas hacen visible cualquier diferencia no buscada; los
cambios de fechas se introducen como aviso, no como corrección automática.
**Aceptación**: las seis salidas doradas permanecen idénticas salvo en los casos
que el cambio declara; la ruta crítica aparece sin modificar fechas.

### F6 — Infraestructura (una sesión, riesgo medio)

Ayuda de reportes, migración `0002` que absorbe el `ALTER` heredado, función única
de recorrido de jerarquía y división del módulo de presupuesto.

**Puede romper**: arranque y pantallas, si un refactor mueve algo.
**Red**: la migración se aplica sobre una copia y se verifica conteo de filas;
el refactor de jerarquía se valida comparando las tres salidas (pantalla, PDF,
Excel) antes y después.
**Aceptación**: base antigua migra sin perder filas; las tres salidas coinciden.

### F7 — Portabilidad (una sesión, riesgo bajo)

Exportar e importar proyecto completo con validación de versión de esquema.

**Red**: se importa en una base nueva, nunca sobre la existente sin confirmación.

---

## 4. Lo que NO se hará (para no introducir riesgo)

- Migrar a columnas `TEXT` para decimales: ya evaluado y descartado en ADR-003.
- Reescritura masiva de repositorios o de la UI "aprovechando" otra tarea.
- Cambiar el esquema de forma destructiva o renombrar columnas existentes.
- Introducir dependencias nuevas sin justificar (la prueba de texto de PDF puede
  hacerse sobre el flujo de contenido, sin `pypdf`).
- Operaciones de Git por mi parte.

---

## 5. Recomendación final

Empezar por **F0 + F1 en una sola sesión corta**: son media sesión cada una, no
cambian cálculos y dejan dos protecciones permanentes (respaldo antes de importar
y verificación automatizada) más la garantía de que ningún dato de ejemplo entra
en tu base.

Después, **F2** para tener los reportes con identidad institucional, que es lo que
más se ve.

Y dejar **F5 (cronograma)** para cuando existan las pruebas doradas: es la única
fase donde un error podría cambiar cifras que ya presentaste.

Total estimado: **7 sesiones**, con `pytest` en verde al cierre de cada una y
transición escrita.

---

## 6. Definición de terminado

1. Prueba que falla antes y pasa después (o comprobación manual registrada).
2. `pytest -q` en verde, sin omitidas nuevas.
3. Respaldo previo y `.bak` del archivo tocado, con reversión escrita.
4. `_contx.md` del módulo y transición actualizados.
5. Sin `float` en `src/nucleo/` ni ruptura de la separación núcleo/UI.

---

## 7. Estado de avance

| Fase | Estado | Evidencia |
|---|---|---|
| F0 Blindaje | **Completada** | `verificar.ps1` en verde; respaldo probado antes de Excel y `.pro` |
| F1 Datos de ejemplo | **Completada** | 94 pruebas; `Ctrl+S` sin editar no escribe nada |
| F2 Membrete y tema Excel | **Completada** | `membrete.py` y `plantilla_excel.py`; 106 pruebas; sin configuración la salida no cambia |
| F3 Plantilla e importador | **Completada** | 4 hojas, validación por nombre y por fila, modo estricto y compatibilidad con el formato anterior |
| F4 Planillas | **Completada** | Repositorio con sincronización, carga, `Ctrl+S` y 117 pruebas |
| F5 Cronograma | **Completada** | 5 pruebas doradas, ruta crítica y cuadre exacto de recursos; las fechas no cambiaron |
| F6 Infraestructura | **Completada** (salvo división cosmética de `modulo_presupuesto`) | Ayuda de reportes, migración 0002 y recorrido único de jerarquía |
| F7 Portabilidad | **Completada** | Archivo `.sispru` con validación de formato y versión, y reversión si falla |

Registro detallado: `docs/transiciones/transicion_20261205_0845.md`.
