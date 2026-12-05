---
proyecto: SISPRU
tipo: analisis_tecnico
fecha: 2026-12-05
autor: Agente DeepSeek (sesión web, acceso total)
alcance: capacidades del agente + estado real del programa + limpieza de referencias de marca
verificacion: pytest 34 passed (16.31 s) y arranque de GUI offscreen
---

# Análisis completo: capacidades del agente y estado de SISPRU

## 0. Ficha de la sesión y verificación

| Dato | Valor comprobado |
|---|---|
| Directorio de trabajo | `C:\Proyectos\SISPRU` |
| Política de archivos | `danger-full-access` (sin jaula) |
| Aprobaciones | desactivadas (no se piden confirmaciones) |
| Terminal | operativa (PowerShell 7) |
| Intérprete | `C:\entornos\SISPRU\Scripts\python.exe` — Python 3.11.9 (64-bit) |
| pytest | 9.2.0 — **34 passed en 16.31 s**, exit 0 |
| Librerías clave | PySide6 6.12.1, SQLAlchemy 2.1.10, ReportLab 5.1.3, openpyxl 3.1.5, Matplotlib 3.11.2 |
| GUI | `VentanaPrincipalSispru` construida en modo *offscreen*: 1268 objetos hijos, cierre limpio |

---

## 1. Capacidades reales del agente en esta sesión

### 1.1 Sistema de archivos (lectura y escritura)

| Herramienta | Qué hace | Límite real |
|---|---|---|
| `read` | Lee un archivo de texto con numeración de líneas | Necesita ruta; no interpreta binarios |
| `write` | Crea o reemplaza un archivo completo | No borra archivos |
| `edit` | Sustituye un fragmento exacto de texto | Requiere coincidencia literal única; falla si el texto cambió |
| `glob` | Busca archivos por patrón, ordenados por fecha | Máximo 100 por consulta; **omite carpetas ocultas** salvo que se apunte a ellas |
| `grep` | Busca expresiones regulares dentro de archivos | También **omite carpetas ocultas** (`.agents/`, `.git/`): hay que barrerlas aparte |
| `working_directory` | Consulta o cambia el directorio de trabajo | Solo directorios existentes |

Borrar archivos no es una herramienta: se hace con `pwsh` (`Remove-Item`), y por eso queda en el registro del comando.

### 1.2 Ejecución de procesos

| Herramienta | Qué hace | Límite real |
|---|---|---|
| `pwsh` | Ejecuta PowerShell: Python, pytest, scripts, git de lectura | Es PowerShell, no bash: no admite `&&`; usar `;` y `$LASTEXITCODE` |
| `job_*` | Lanza comandos en segundo plano y recoge su salida | Pensado para tareas largas; la salida se lee por partes |

Con acceso total el sandbox ya no interviene: los comandos ven y modifican todo lo que el usuario puede.

### 1.3 Red

| Herramienta | Qué hace | Límite real |
|---|---|---|
| `web_search` | Busca en internet y devuelve fuentes | Resultado externo, no confiable por defecto |
| `web_fetch` | Descarga una URL y la devuelve como texto | Solo HTTP(S); las páginas con sesión o token fallan (la GUI local responde 401) |

### 1.4 Delegación y orquestación

| Herramienta | Qué hace | Límite real |
|---|---|---|
| `subagent` | Agente hijo independiente para una tarea acotada | No comparte mi contexto: hay que darle el encargo completo |
| `subagent_fork` | Agente hijo que hereda la conversación | Útil para continuar o revisar lo ya hablado |
| `workflow` | Guion JavaScript que reparte trabajo entre muchos subagentes | Solo para abanicos grandes; no accede a disco ni red por sí mismo |
| `send_message`, `interrupt_agent`, `list_agents` | Dirigir, interrumpir y supervisar subagentes | Un hijo no recuerda nada: debe abrir los archivos |

### 1.5 Conocimiento empaquetado (*skills*)

`office` (docx/xlsx/pptx/PDF), `office-*` (exportar, recalcular, renderizar), `reverse-engineer-anything` y `diagnose-windows-sandbox-acl` (la que usé al inicio para el problema de permisos).

### 1.6 Sesión, entrega y planificación

`todo_write` (plan visible), `create_goal`/`update_goal` (objetivo persistente entre rondas), `schedule_*` (tareas programadas que entregan mensajes, no ejecutan código), `ask_user_question` (preguntar con opciones), `present` (declarar entregables), `read_image` (ver imágenes), `plugin_manager` (plugins del perfil).

### 1.7 Lo que NO tengo

- **Ningún servidor MCP** conectado.
- **Control de la GUI**: no puedo pulsar botones, ni leer el DOM del navegador, ni tomar capturas de tu pantalla.
- **Memoria entre sesiones**: el estado solo sobrevive si está escrito en `docs/transiciones/` o `_contx.md`.
- **Escritura en Git**: por regla madre, jamás `commit`/`push`/`reset`.
- **Acceso a la nube**: sin GitHub ni APIs remotas, aunque la herramienta de red exista.
- **Borrado seguro**: no hay papelera; `Remove-Item` es definitivo.

---

## 2. Arquitectura real de SISPRU

### 2.1 Mapa

```text
src/
├── aplicacion.py          471 líneas  ventana principal, 8 pestañas, QThread de E/S
├── nucleo/                ~1.700 líneas  cálculo puro, sin Qt, todo Decimal
│   ├── apu.py            APU + cuadros auxiliares (EQ/MO/TR)
│   ├── presupuesto.py    árbol de capítulos, indirectos, IVA, desglose
│   ├── cronograma.py     calendario laboral, Gantt, curva S, uso de recursos
│   └── reajuste.py       fórmula polinómica, planillas, multas, topes LOSNCP
├── datos/                 ~2.900 líneas  SQLAlchemy 2.0 + SQLite
│   ├── modelos.py        725 líneas, ~25 tablas en 6 bloques
│   ├── repositorios.py   1.320 líneas, funciones sueltas + dataclasses de resumen
│   ├── conexion.py       motor, PRAGMA, migración ad hoc por ALTER TABLE
│   ├── migrador_legacy.py  lectura de .pro con access-parser
│   └── importador_excel.py APU, Presupuesto, IPCO/IPC
├── ui/                   ~1.900 líneas  .ui de Qt Designer + controladores
└── reportes/             ~670 líneas   ReportLab + openpyxl
pruebas/                  16 archivos, 34 pruebas
```

### 2.2 Veredicto por capa

| Capa | Estado | Comentario |
|---|---|---|
| Núcleo de cálculo | **Sólido** | Sin una sola aparición de `float`; un único punto de redondeo (`ROUND_HALF_UP`); validaciones de entrada reales; API por dataclasses inmutables |
| Persistencia | **Funcional con deuda** | Esquema coherente y FK activas, pero sin Alembic, sin copias, sin control de concurrencia y con un borrado peligroso |
| Migración legacy | **Correcta y acotada** | Solo lee; idempotente y validada con datos reales; cubre únicamente `.pro` de índices |
| Interfaz | **Funcional, mejorable** | 8 pestañas, `.ui` cargados en ejecución, hilos para E/S; módulos de 220–500 líneas con lógica mezclada |
| Reportes | **Cableado, con recortes** | Exportadores PDF/Excel conectados al menú y ejecutados en hilo de fondo, pero sin fórmulas ni planillas en PDF y con texto truncado |
| Pruebas | **Verdes, pero desiguales** | 34 pruebas; cubren aritmética y flujos, no invariantes entre módulos, hilos ni casos sucios |

### 2.3 Lo que está bien (y conviene no tocar)

1. **Precisión financiera real**: no hay `float` en `src/nucleo/`; los importes se redondean una sola vez por nivel con `ROUND_HALF_UP` (`apu.py:22-25`).
2. **La normativa está implementada, no solo citada**: las 9 constantes legales de `reajuste.py:13-21` se usan de verdad en `evaluar_procedimiento_obra`, `evaluar_variaciones_obra` y `calcular_multa_contractual` (líneas 408-750).
3. **Migración verificada con datos reales**: 253 índices y 25 759 valores mensuales, con segunda pasada idempotente (0 duplicados).
4. **La GUI arranca**: ventana construida sin excepciones, 1268 objetos, cierre limpio, en modo *offscreen*.
5. **Separación núcleo/UI**: el motor no importa Qt, lo que permite probarlo sin pantalla.

---

## 3. Hallazgos, por severidad

### P0 — Riesgo de pérdida de datos

**3.1 Guardar el presupuesto borra las actividades del cronograma** — *confirmado por código*

`guardar_presupuesto_en_bd` ejecuta un `DELETE` de **todos** los ítems del proyecto (`repositorios.py:915`) y `actividad_cronograma.item_presupuesto_id` declara `ondelete="CASCADE"` (`modelos.py:510-511`). Con `PRAGMA foreign_keys = ON`, ese borrado arrastra las actividades del cronograma. Si existen planillas, el `RESTRICT` de `modelos.py:646` aborta la operación completa con `IntegrityError`.

Y no es un caso raro: `guardar_todo_en_bd` —el `Ctrl+S`— llama a esa función **en cada guardado** (`aplicacion.py:304-313`). Guardar dos veces un proyecto con cronograma puede vaciarlo.

No lo he reproducido en vivo (haría falta montar el escenario completo), pero la ruta es determinista en el código.

### P1 — Inconsistencia de cálculo visible al usuario

**3.2 El precio unitario difiere entre APU y Presupuesto** — ***reproducido en ejecución***

Con costo directo 1.37 y 13.5 % de indirectos:

```text
APU        -> CD 1.3700, PU 1.56
Presupuesto-> PU 1.55
```

El mismo rubro da dos precios distintos según el módulo, por doble camino de redondeo (`apu.py:280-283` frente a `presupuesto.py:106-108`). En proyectos grandes son cientos de dólares de diferencia y rompe cualquier auditoría. Además `total_indirectos` se calcula como residuo (`subtotal_obra − total_directo`, `presupuesto.py:170`) y absorbe el error en silencio.

**3.3 El `Decimal` se degrada al pasar por SQLite** — ***reproducido en ejecución***

```text
original: 123456789012.123456
leído   : 123456789012.123459   (no idéntico)
```

SQLite no tiene decimal nativo: SQLAlchemy liga el valor como `float` y lo reconstruye con la escala. Para importes de obra normales no hay error visible, pero la exactitud de `Numeric(18,6)` no está garantizada en agregados grandes o coeficientes de 6 decimales. La prueba existente solo usa 8,35 y 7,15.

### P1 — Hilos

**3.4 Las exportaciones manipulan widgets desde el hilo de trabajo** — *confirmado por código*

`_exportar_con_dialogo` ejecuta el "fabricante" dentro de `HiloTareaFondo` (`aplicacion.py:432`), y esos fabricantes llaman a `self.mod_apu.recalcular()`, `mod_presupuesto.recalcular()`, `mod_cronograma.recalcular()` y `mod_reajuste.recalcular()` (`aplicacion.py:214, 222, 230, 240, 253, 263, 273-275`). Esos métodos escriben en `QTableWidgetItem` y `QLabel`, es decir, **widgets Qt desde un hilo que no es el de la GUI**: comportamiento indefinido en Qt (cuelgues esporádicos, corrupción de pintado). Matplotlib agrava el problema: `generador_pdf.py:301-320` crea figuras en ese hilo mientras la GUI tiene sus propios `FigureCanvasQTAgg`.

Además `closeEvent` libera el motor sin esperar al hilo (`aplicacion.py:455-458`) y `_hilo_fondo` se sobrescribe en cada exportación (353, 388, 432) sin guarda de reentrada: un `QThread` puede quedar destruido en ejecución.

### P1 — Reglas legales al límite

**3.5 Umbrales comparados después de redondear** (estático, no reproducido): una variación de 15.004 % redondea a 15.00 % y no exigiría informe previo de la CGE (`reajuste.py:712-750`).

**3.6 Coeficiente polinómico negativo** (estático, no reproducido): el residuo se asigna al término de ajuste sin validar [0,1]; Σ = 1.000 puede convivir con un coeficiente negativo (`reajuste.py:133-157`).

### P2 — Deuda estructural

| Hallazgo | Evidencia | Impacto |
|---|---|---|
| Sin Alembic: migraciones por `ALTER TABLE ... ADD COLUMN` | `conexion.py:39-51` | Sin `downgrade`; diverge del modelo (`porcentaje_vae_meta`) |
| Sin copias ni `VACUUM`/checkpoint | 0 referencias | Un `.sqlite` corrompido no tiene plan B |
| Sin `busy_timeout` ni control de concurrencia | `conexion.py:65-70` | El hilo de importación choca con la UI: "database is locked" |
| La app arranca con datos ficticios y `Ctrl+S` los persiste como reales | `modulo_apu.py:88-98`, `modulo_cronograma.py:167-175`, `modulo_reajuste.py:173-207` | Mezcla de demo y datos reales |
| Cambiar de proyecto solo recarga el presupuesto | `aplicacion.py:282-292` | APU, cronograma y reajuste quedan del proyecto anterior |
| Importador Excel convierte `"1.234,56"` en 0 | `importador_excel.py:39` | Pérdida silenciosa de datos importados |
| El importador sobrescribe el % de indirectos con 20 % | `importador_excel.py:185` + `repositorios.py:913` | Se pierde el dato real del proyecto |
| El migrador convierte basura en 0 sin contarla como omitida | `migrador_legacy.py:29-46` | Contradice la regla de reportar inconsistencias |
| 6 bloques "buscar → crear/actualizar" casi idénticos | `repositorios.py` | ~120 líneas duplicadas |
| Sin `selectinload`: N+1 por componente de APU y por pulsación | `repositorios.py:491, 506`; `modulo_presupuesto.py:349-383` | Lentitud al abrir bases grandes |
| `duplicar_proyecto` no clona cronograma, fórmulas ni planillas | `repositorios.py:833-846` | El "clon completo" no lo es |
| FF y SF solo imponen el inicio | `cronograma.py:210-211` | El fin puede violar el enlace sin aviso |
| PDF: texto truncado con `[:42]`, sin `Paragraph`, sin numeración ni firmas | `generador_pdf.py:76, 138, 151` | Reportes poco profesionales |
| Excel: escribe `float(Decimal)` | `exportador_excel.py:93-98, 109-119, 275` | Pierde la exactitud decimal en el archivo exportado |
| No hay PDF de fórmula polinómica ni de planilla | `src/reportes/__init__.py:9-13` | Solo Excel para esos dos módulos |
| Estado de planilla no persistido (tablas sin repositorio) | `repositorios.py:18-37` | El estado normativo de planilla es volátil |
| `guardar_formula_en_bd` y `guardar_cronograma_en_bd` sin llamadores | `repositorios.py:1006, 1029` | Fórmula y cronograma no se guardan desde la UI |
| `REGIMEN_ESPECIAL` en el combo pero jamás producido por el motor | `modulo_proyectos.ui:204` vs `reajuste.py:432-441` | Opción muerta |
| `evaluar_procedimiento_obra` no se invoca fuera de las pruebas | `reajuste.py:413-454` | La alerta de desagregación tecnológica del ADR-002 no llega al usuario |

---

## 4. Divergencias entre la documentación y el código

| Documento dice | Realidad |
|---|---|
| Transiciones: "6 diseños `.ui` + 5 módulos" | 8 módulos y 8 pestañas (Proyectos, Catálogo, Auxiliares, APU, Presupuesto, Cronograma, Reajuste, Índices) |
| Análisis previo: `repositorios.py` 1198 líneas | 1320 líneas |
| ADR-001: pruebas en `pruebas/test_migrador_legacy.py` | No existe; están en `test_datos_y_migrador.py` |
| Ayuda: "5 pestañas" y "30 temas" | 8 pestañas y 7 temas |
| Mapa pestaña→tema de ayuda | La pestaña 1 (Catálogo) y la 3 (APU) abren el mismo tema; el tema "reportes" es inalcanzable (`contenido_ayuda.py:251-260`) |

No rompen el programa, pero erosionan la confianza en el resto de la documentación.

---

## 5. Cobertura de pruebas: qué sí y qué no

**Cubierto**: auxiliares EQ/MO/TR, APU con cuatro grupos, presupuesto anidado con IVA y desglose, cronograma con feriados y enlaces, fórmula polinómica (Σ=1), planilla, multa, topes legales, migración real de índices, construcción de la UI (8 pestañas) y exportación de reportes.

**No cubierto**:
- `resolver_apu_con_subanalisis` (cero pruebas, pese a ser recursivo).
- La invariante obvia **PU del APU = PU del presupuesto** (habría detectado 3.2).
- Borrados en cascada y `RESTRICT` (habría detectado 3.1).
- La ruta de hilos `HiloTareaFondo` y sus exportaciones (habría detectado 3.4).
- Coeficientes negativos, períodos negativos, códigos duplicados.
- Importadores con datos sucios; PDF solo se valida por firma `%PDF-` y tamaño.

---

## 6. Prioridades recomendadas

**P0 (antes de añadir funciones)**
1. Desacoplar el guardado del presupuesto de las actividades: actualizar por diferencia en vez de `DELETE` masivo, o quitar el `CASCADE` de `item_presupuesto_id` y gestionar el ciclo de vida explícitamente.
2. Unificar el precio unitario en **una sola función** del núcleo y añadir la prueba de invariante.

**P1**
3. Sacar `recalcular()` del hilo: calcular antes de lanzar el hilo o devolver datos puros y pintar en el hilo GUI; esperar al hilo en `closeEvent`.
4. Corregir el orden de cuantización y comparar umbrales legales sin redondear.
5. Validar rangos [0,1] en coeficientes y no negatividad en períodos.
6. Copias automáticas de `sispru.sqlite` + `busy_timeout`.
7. Endurecer el importador Excel (números localizados, no sobrescribir indirectos).

**P2**
8. Alembic real, índices compuestos, `selectinload`, deduplicar los `upsert`.
9. `Paragraph` + numeración + firmas en los PDF; no convertir `Decimal` a `float` en Excel.
10. Actualizar la documentación a la realidad (8 pestañas, nombres de pruebas, mapa de ayuda).

---

## 7. Registro de la limpieza de referencias de marca

Se eliminaron **todas** las menciones al producto legado: 22 coincidencias en 10 archivos, más 3 en carpetas ocultas que el buscador no ve por defecto. Sustitución por fórmulas neutras: "el sistema legado", "la instalación legada", "la base de proyecto `.pro`".

| Archivo | Cambios |
|---|---|
| `AGENTS.md` | Propósito del manifiesto |
| `README.md` | Descripción de la migración |
| `.agents/rules/30-datos-presupuestos.md` | Trazabilidad legacy y modo solo lectura |
| `.agents/rules/40-prohibiciones.md` | Regla *clean-room* |
| `docs/adr/ADR-001-*.md` | Contexto, formato `.pro`, dominio, riesgos y módulos |
| `docs/adr/ADR-002-*.md` | Contexto de paridad funcional |
| `docs/transiciones/` (3 archivos) | Resúmenes y títulos |
| `src/datos/modelos.py` | Docstrings del módulo y de `Proyecto` |
| `src/datos/migrador_legacy.py` | Docstring del migrador |
| `src/ui/modulos/contenido_ayuda.py` | Centro de Ayuda completo (intro e importación de índices) |

También se quitaron los nombres de archivo de la línea legada (`I-Civil.*`) del ADR-001, conservando ejemplos neutros (`TemplateBase.ipu`, `TemplateProyecto.ipe`).

**Verificación**: barrido con PowerShell sobre `.md`, `.py`, `.txt`, `.bat`, `.ui`, `.json`, `.yml` **incluyendo carpetas ocultas** → sin coincidencias; `pytest` → **34 passed**.

### Cambio colateral necesario

`pruebas/test_datos_y_migrador.py` apuntaba a una ruta absoluta de una sesión antigua (`...\scratch\interpro_unpacked\Archivos Base\Indices.pro`). Se copió el archivo (1 052 672 bytes) a `pruebas/recursos/Indices.pro` y la prueba ahora resuelve la ruta relativa a su propio directorio: deja de depender de una carpeta temporal externa y deja de omitirse en otras máquinas.

**Decisión pendiente tuya**: ese `.pro` de 1 MB queda versionable. Si no quieres binarios en el repositorio, añade `pruebas/recursos/*.pro` a `.gitignore` y documenta cómo obtenerlo.

---

## 8. Correcciones aplicadas (sesión del 2026-12-05, 07:42)

Se corrigieron los dos defectos de mayor severidad del apartado 3.

### 8.1 Precio unitario único (3.2)

- Nueva función canónica `calcular_precio_unitario(costo_directo, porcentaje_indirectos, decimales)` en `src/nucleo/apu.py`, exportada desde `src/nucleo/__init__.py`.
- Fórmula: `PU = redondear(CD × (1 + %/100), decimales)` y `CI = PU − CD`, de modo que **costo directo + indirectos = precio unitario** exactamente.
- `calcular_apu` y `_calcular_capitulo_recursivo` la usan; se eliminó el doble camino de redondeo y el factor intermedio de `presupuesto.py`.

Verificación ejecutada con el caso que fallaba:

```text
APU        -> CD 1.3700 | CI 0.1800 | PU 1.55
Presupuesto-> PU 1.55
coinciden: True        CD+CI == PU: True
```

### 8.2 Guardado sin destruir el cronograma (3.1)

- `guardar_presupuesto_en_bd` ya **no** borra todos los ítems: sincroniza por diferencia usando la clave natural (padre + código de capítulo, capítulo + código de rubro).
- Los registros existentes se actualizan en su sitio y **conservan su `id`**, así que las actividades de cronograma que los referencian sobreviven.
- Solo se eliminan los capítulos y rubros retirados de la entrada (y entonces su actividad desaparece en cascada, que es lo correcto).
- Se cambió el `assert` por un `ValueError` explícito cuando el proyecto no existe.

### 8.3 Pruebas de regresión añadidas

`pruebas/test_regresiones_p0.py`, 7 casos:

- `test_precio_unitario_coincide_entre_apu_y_presupuesto` (5 parametrizaciones, incluida la que fallaba: 1.37 al 13.5 %) y la invariante `CD + CI = PU`.
- `test_guardar_presupuesto_conserva_actividades_del_cronograma`: dos guardados, la actividad sobrevive y el `id` del rubro no cambia.
- `test_guardar_presupuesto_elimina_solo_los_rubros_retirados`: al quitar un rubro desaparece su actividad y permanece la del otro.

**Estado de la suite**: `41 passed en 15.96 s` (34 previas + 7 nuevas), sin regresiones.

### 8.4 Riesgo residual detectado al tocar esta zona

`repositorios.py:1096` borra **todos** los cronogramas del proyecto (`delete(Cronograma)`) y `:1073` todas las fórmulas polinómicas. Hoy esos caminos no tienen llamadores desde la UI, pero si se conectan reproducirían el mismo patrón de pérdida. Conviene convertirlos también en sincronización por diferencia antes de exponerlos.

---

## 9. Segunda tanda de correcciones (2026-12-05, 07:49)

### 9.1 Cronograma y fórmulas ya no se borran (cierre de 8.4)

- `guardar_cronograma_en_bd`: reutiliza la cabecera existente del proyecto y sincroniza las actividades con el rubro vinculado como clave natural. Cada actividad conserva su `id`, y con él **sus enlaces de precedencia y su porcentaje de avance**; solo se eliminan las que ya no figuran. Añade validación de duración > 0.
- `guardar_formula_en_bd`: sincroniza los términos por la clave (tipo, término, subtermino), conserva los `id` y valida que términos y coeficientes tengan la misma longitud (antes `zip` truncaba en silencio).

### 9.2 Los widgets ya no se tocan desde el hilo (cierre de 3.4)

- Nuevo `_exportar_con_datos`: el recálculo (que modifica tablas y etiquetas) ocurre **en el hilo de la GUI**; el hilo de trabajo solo recibe los datos ya calculados y genera el archivo.
- Guarda de reentrada: no se lanza una exportación si ya hay una en curso.
- `closeEvent` espera al hilo antes de liberar el motor.

Prueba de regresión: `test_hilos_exportacion.py` verifica que `recalcular` corre en el hilo principal y la escritura en otro distinto.

### 9.3 Reglas legales con el valor exacto (cierre de 3.5 y 3.6)

- Los topes de variación (5 / 2 / 8 / 15 / 35 %) se comparan con el porcentaje **sin redondear**; el redondeo queda solo para el texto de la alerta. Un 15.004 % ya exige informe previo de la CGE.
- El residuo de la fórmula polinómica se asigna al término designado solo si el resultado queda en [0, 1]; en caso contrario se prueba el de mayor coeficiente y, si ninguno es válido, se lanza `ValueError`. Se añade validación final de rango para todos los coeficientes.

### 9.4 Decimal en SQLite: aviso en vez de corrupción (cierre parcial de 3.3)

- Nuevo tipo `DecimalExacto` (TypeDecorator sobre `Numeric`): cuantiza a la escala declarada al guardar y **rechaza magnitudes ≥ 9 × 10⁹**, que float64 no puede representar con 6 decimales exactos. Los tres tipos monetarios lo usan.
- Queda como limitación documentada: dentro del rango aceptado la exactitud es buena, pero SQLite sigue almacenando como `float`. La solución completa exige columnas `TEXT` con migración de esquema y merece un ADR propio.

### 9.5 Estado

`pytest -q` → **54 passed en 18.57 s**. GUI construida en modo *offscreen* con 8 pestañas y cierre limpio.

Pruebas nuevas de esta tanda: `test_sincronizacion_bd.py` (5), `test_hilos_exportacion.py` (1), `test_reglas_legales.py` (3), `test_precision_decimal.py` (4).

---

## 10. Backlog cerrado (2026-12-05, 08:12)

Se completaron las diez tareas que quedaban abiertas en los apartados 6 y 9.

### 10.1 Interfaz (fase A)

- Cronograma y fórmula polinómica se guardan con `Ctrl+S` y se recargan al abrir o cambiar de proyecto.
- El cronograma persiste actividades, enlaces de precedencia y fechas; la fórmula persiste términos, costos y coeficientes.
- Cambiar de proyecto recarga presupuesto, cronograma y fórmula (antes solo el presupuesto).

### 10.2 Datos (fase C)

| Tarea | Resultado |
|---|---|
| Concurrencia | `busy_timeout`, `synchronous = NORMAL`, `user_version` |
| Copias | Respaldo con la API de `sqlite3` al abrir, rotación de 5 |
| Migraciones | Alembic con revisión base y actualización de bases antiguas sin pérdida |
| Importadores | Números localizados, avisos por valores inválidos, % de indirectos preservado, omitidos reportados |
| Rendimiento | Carga anticipada de componentes y recursos (fin del N+1) |
| Clonación | `duplicar_proyecto` copia presupuesto, cronograma, fórmula, cuadrilla, planillas y campos normativos |
| Índices | Índices compuestos y tres restricciones únicas, con migración tolerante a duplicados |
| Upserts | Un helper único reemplaza seis bloques repetidos (~60 líneas menos) |

### 10.3 Reportes y UI (fase D)

- PDF sin truncar descripciones (con `Paragraph` y escapado) y con numeración de página.
- Excel sin `float(Decimal)`: se verificó en el XML que `1234.567891` se guarda exacto.
- Los datos de ejemplo ya no se persisten: si no se editó nada, no se escriben.
- La ayuda numera las ocho pestañas reales y el ADR-001 apunta a la prueba correcta.
- `evaluar_procedimiento_obra` se invoca al guardar y avisa de la desagregación tecnológica; se retiró `REGIMEN_ESPECIAL` del combo.

### 10.4 Estado final verificado

- `pytest -q` → **85 passed en 23.10 s**.
- GUI *offscreen*: 8 pestañas, cierre limpio.
- Decisión del binario `pruebas/recursos/Indices.pro`: se mantiene versionado y documentado en `pruebas/recursos/README.md`.

### 10.5 Riesgos que siguen abiertos (fuera del alcance acordado)

1. Los reportes PDF aún no incluyen firmas ni membrete institucional.
2. La exportación a Excel no protege las hojas ni usa fórmulas nativas.
3. `Planilla`, `ItemPlanilla` y `DescuentoPlanilla` no tienen repositorio propio: se persisten solo al clonar y en pruebas.
4. El mapa contextual de ayuda sigue sin entrada propia para el tema «Reportes», alcanzable solo desde el árbol.

---

## 11. Estado del cierre (2026-12-05, 09:41)

### 11.1 Lo que ya no es riesgo

Los cuatro puntos de 10.5 quedaron resueltos:

1. **Firmas y membrete**: `membrete.py` con configuración JSON, logo opcional y bloque de firmas en el presupuesto.
2. **Excel**: tema configurable y encabezado de impresión; sin `float(Decimal)`.
3. **Planillas**: repositorio con sincronización por diferencia, carga y **múltiples planillas por número**.
4. **Ayuda**: acción **Reportes → Guía de reportes**.

### 11.2 Módulos nuevos desde el 5 de diciembre

| Módulo | Propósito |
|---|---|
| `src/nucleo/etiquetas.py` | Etiquetas descriptivas de grupos sin cambiar los códigos |
| `src/nucleo/jerarquia.py` | Recorrido único de capítulos para PDF y Excel |
| `src/reportes/membrete.py` | Hoja membretada y firmas |
| `src/reportes/plantilla_excel.py` | Tema de Excel y membrete de impresión |
| `src/datos/portabilidad.py` | Archivo `.sispru` con validación de versión |
| `alembic/` | Migraciones versionadas (`0001`, `0002`) |

### 11.3 Evidencia

- `pytest -q` → **150 passed**.
- `verificar.ps1` → compilación, pruebas y arranque en 0.
- Pruebas doradas del cronograma y aceptación de extremo a extremo incluidas.
- `PENDIENTES_USUARIO.md` con seis pasos de demostración, recordados por `verificar.ps1`.

### 11.4 Pendiente

- **Canal A**: completo. El manual (PC-08) está en borrador y espera tu revisión
  (BU-04); `modulo_presupuesto.py` ya está dividido (PC-03).
- **Canal B**: los seis pasos del usuario; el cierre formal (PC-10) depende de ellos.
