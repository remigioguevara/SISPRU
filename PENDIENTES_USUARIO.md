# Pendientes del usuario — SISPRU

> **Qué es este archivo**: los pasos que **solo puedes hacer tú** porque requieren
> mirar la pantalla, usar tu logo o tus datos, o ejecutar Git. Lo que depende del
> código lo resuelvo yo; esto es lo que necesita tu demostración.
>
> **Cómo se usa**: marca `[x]` cuando completes un paso. `verificar.ps1` lee este
> archivo y te recuerda cuántos quedan.

Estado: **0 de 6 completados**.

---

## ¿Qué archivos necesito para cada paso?

Casi ninguno. Las pruebas automáticas (las 139) ya se ejecutaron con archivos
generados por el propio sistema en carpetas temporales; **no necesitan nada tuyo**.
Los pasos de esta lista son la demostración manual, y esto es lo que requiere cada
uno:

| Paso | Archivo necesario | ¿Obligatorio? | Si no lo tienes |
|---|---|---|---|
| BU-01 Membrete | Una imagen de logo (`.png` o `.jpg`) | **Opcional** | Se valida solo la geometría con cualquier imagen, o sin logo |
| BU-02 Recorrido | **Ninguno**: la plantilla la genera la app | No | Usa la plantilla y un proyecto de ejemplo creado por ti |
| BU-03 Respaldo | Tu base `datos\sispru.sqlite` (la crea la app) | Sí, pero es tuya | Siempre existe si has usado el sistema |
| BU-04 Manual | Ninguno | — | — |
| BU-05 Commit | Ninguno (solo el repositorio) | — | — |
| BU-06 Decisión | Ninguno | — | — |

**Ningún paso exige archivos `.ipu`, `.ipe` ni `.pro`**, ni software externo. Si
en algún momento hiciera falta un archivo legado, se pediría explícitamente y se
usaría en solo lectura.

---

## BU-01 · Revisar el membrete con un logo real

**Por qué tú**: hay que ver el PDF impreso o en pantalla para juzgar si el logo y
la banda se ven bien; yo solo puedo comprobar que el archivo se genera.

1. Copia la plantilla de ejemplo:
   ```powershell
   Copy-Item recursos\plantillas\membrete.ejemplo.json recursos\plantillas\membrete.json
   ```
2. Pon tu logo en `recursos\plantillas\logo_entidad.png` y escribe esa ruta en el
   campo `"logo"` del JSON.
3. Completa `entidad`, `ruc`, `direccion` y las firmas.
4. Abre SISPRU y exporta un presupuesto a PDF (menú Reportes).
5. Revisa: logo sin deformar, banda sin solapar la tabla, firmas al final.

**Si algo se ve mal**, dime qué (por ejemplo «el logo tapa el título») y lo ajusto.

- [ ] BU-01 completado

---

## BU-02 · Recorrido de aceptación en la aplicación real

**Por qué tú**: las pruebas automáticas usan bases temporales; esto valida tu
flujo real con tu base.

Con `lanzar_sispru.bat` abierto:

1. Crea un proyecto con sus datos (pestaña 1) y guárdalo con `Ctrl+S`.
2. Importa la plantilla de rubros (Archivo → Importar Excel) y revisa que no haya
   filas rechazadas.
3. Revisa un APU y comprueba que el precio unitario coincide con el presupuesto.
4. Programa el cronograma y mira que aparezca la **ruta crítica**.
5. Calcula la fórmula y la planilla; guarda con `Ctrl+S`.
6. Cierra la aplicación y vuelve a abrirla: todo debe reaparecer.
7. Exporta el presupuesto a PDF y a Excel.
8. Exporta el proyecto (`.sispru`) e impórtalo en otra base.

**Anota cualquier diferencia de cifras o de pantalla** y pásamela.

- [ ] BU-02 completado

---

## BU-03 · Restaurar un respaldo (simulación)

**Por qué tú**: se hace sobre tu base real; conviene que veas el procedimiento
para poder repetirlo sin ayuda.

1. Cierra SISPRU.
2. Copia el archivo más reciente de `datos\respaldos\` a una carpeta temporal.
3. Renombra `datos\sispru.sqlite` a `sispru.sqlite.antes` (no lo borres).
4. Copia el respaldo como `datos\sispru.sqlite`.
5. Abre SISPRU y comprueba que tus proyectos están.
6. Si algo falta, restaura el `.antes` y avísame.

- [ ] BU-03 completado

---

## BU-04 · Revisar el manual de operación

**Por qué tú**: valida que las instrucciones se entiendan sin conocimiento previo.

Cuando esté disponible `docs/manual_operacion.md`, léelo y dime qué paso no se
entiende o qué falta. Se corrige hasta que puedas seguirlo tú solo.

- [ ] BU-04 completado

---

## BU-05 · Crear el commit y la etiqueta de versión

**Por qué tú**: por regla del proyecto yo no ejecuto operaciones de Git.

Cuando el checklist técnico esté cerrado, te entrego el mensaje redactado y tú
ejecutas algo equivalente a:

```powershell
git add -A
git commit -m "<mensaje que te entregue>"
git tag -a v1.0.0 -m "Cierre de la versión 1.0"
```

- [ ] BU-05 completado

---

## BU-06 · Decidir el retiro del formato antiguo de importación

**Por qué tú**: es una decisión de compatibilidad con tus archivos.

Hoy el importador acepta archivos sin la hoja `Instrucciones` (formato viejo),
pero sin validación por fila. Hay que decidir si se mantiene, se avisa o se retira
en una fecha concreta.

- [ ] BU-06 decidido (anota la decisión aquí: ______________________)

---

## Recordatorio automático

Cada vez que ejecutes:

```powershell
.\verificar.ps1
```

al final verás una línea con cuántos pasos de este archivo siguen abiertos.
