# Manual de Operación — SISPRU

> Sistema de Presupuestos y Precios Unitarios para obra pública ecuatoriana.
> Este manual está escrito para que puedas operar SISPRU sin asistencia.

---

## 1. Qué necesitas

- Windows con el entorno oficial instalado en `C:\entornos\SISPRU` (Python 3.11.9).
- El proyecto en `C:\Proyectos\SISPRU`.
- Ningún software adicional: ni Microsoft Office ni Access.

## 2. Cómo abrir la aplicación

| Acceso | Qué hace |
|---|---|
| `lanzar_sispru.bat` | Abre SISPRU directamente |
| `SISPRU.bat` | Abre el entorno y VS Code (para desarrollo) |
| Acceso directo **SISPRU (Aplicación)** del escritorio | Abre la aplicación con su icono |

Si no abre, ejecuta en una terminal:

```powershell
C:\Proyectos\SISPRU\verificar.ps1
```

Ese comando compila, ejecuta las pruebas y arranca la interfaz. Si algo falla, te
dice en qué etapa.

## 3. El flujo de trabajo, pestaña por pestaña

1. **Proyectos y Procesos.** Crea el proyecto: identificador, nombre, contratista,
   régimen, procedimiento, fecha de cierre. Al guardar se calcula la fecha base
   B0 (30 días antes del cierre).
   Para empezar rápido: **Archivo → Nuevo proyecto guiado…** (datos → disciplina →
   vacío o con semillas de rubros).
2. **Catálogo Maestro de Precios.** Administra bases de precios, recursos
   (equipo, mano de obra, materiales, transporte) y la biblioteca de APU.
3. **Cálculos Auxiliares.** Salario real por hora, costo horario de equipo y
   costo de transporte.
4. **Análisis de Precios Unitarios (APU).** Compón cada rubro. El precio unitario
   se calcula igual aquí y en el presupuesto: si ves una diferencia, avísame.
5. **Presupuesto.** Capítulos, rubros, cantidades, indirectos e IVA. Incluye el
   desglose consolidado de recursos.
6. **Cronograma y Curva S.** Duraciones y precedencias (FS, SS, FF, SF). Verás la
   **ruta crítica** en la etiqueta de resumen.
7. **Fórmula Polinómica y Planillas.** Coeficientes (Σ = 1.000), factor de
   reajuste, cuadrilla tipo, planillas y control legal (multas, variaciones).
8. **Índices INEC.** Importa y consulta series históricas (`.pro` o IPCO/IPC).

## 4. Guardar el trabajo

- **`Ctrl+S`** guarda todo lo del proyecto activo: APU, presupuesto, cronograma,
  fórmula y la planilla seleccionada.
- La barra de estado te dice qué se guardó y muestra **proyecto · disciplina** a la
  derecha.
- **Datos de ejemplo**: al abrir, la aplicación muestra datos de muestra. Si
  pulsas `Ctrl+S` sin haber editado nada, **no se guardan** (así no contaminas tu
  base con cifras ficticias). Para usarlos como punto de partida, elige
  **Archivo → Usar datos de ejemplo como reales**, o edita cualquier celda.

### 4.1 Paleta de comandos (`Ctrl+K`)

Una sola entrada para todo. Escribe parte del nombre y elige:

- «guardar», «importar excel», «semillas», «exportar pdf», «exportar proyecto».
- «ir a cronograma» salta a esa pestaña.
- `↑` `↓` para moverse, `Enter` para ejecutar, `Esc` para cerrar.

Es la forma más rápida de operar sin buscar en los menús.

## 5. Planillas múltiples (planillas mensuales)

En la pestaña 7:

- El selector **«Planilla N»** elige la planilla activa.
- **Nueva planilla** toma el siguiente número libre y limpia la tabla.
- `Ctrl+S` guarda **la planilla seleccionada**; al reabrir el proyecto se carga la
  de número más alto.
- Cada planilla conserva sus ítems y descuentos por separado.

## 6. Importar rubros desde Excel

1. **Archivo → Guardar plantilla Excel** genera la plantilla oficial.
2. La plantilla tiene cuatro hojas: **Instrucciones**, **Presupuesto**, **APU** y
   **Listas** (oculta).
3. No renombres hojas ni encabezados: el importador los lee **por nombre**.
4. `Grupo` y `Modo_Rendimiento` tienen lista desplegable; usa las opciones.
5. Importa con **Archivo → Importar Excel**.

Si una fila tiene un error (por ejemplo, cantidad con texto), la importación se
detiene y te muestra **el número de fila y el motivo**. Corrige y reintenta.

> El formato antiguo (sin hoja Instrucciones) todavía se acepta, pero avisa de su
> retiro y **no valida fila por fila**.

## 7. Reportes

- **Menú Reportes** exporta APU, presupuesto, cronograma y fórmula a PDF o Excel.
- **Reportes → Guía de reportes** abre la ayuda del tema.
- **Membrete institucional**: copia `recursos\plantillas\membrete.ejemplo.json` a
  `membrete.json` y completa entidad, RUC, logo y firmas. Sin ese archivo, los
  reportes salen como siempre.
- **Estilos de Excel**: mismo mecanismo con `estilos_excel.ejemplo.json`.
- **Archivo → Abrir plantillas de reportes** abre esa carpeta.

## 8. Llevar un proyecto a otro equipo

- **Archivo → Exportar proyecto…** genera un archivo `.sispru` con todo el
  proyecto (presupuesto, cronograma, fórmula y planilla).
- **Archivo → Importar proyecto…** lo carga en la base actual con un
  identificador nuevo, sin sobrescribir nada.
- Si la versión del archivo no coincide con la del sistema, la importación se
  rechaza con un mensaje claro y no escribe nada.

## 9. Respaldos y restauración

SISPRU respalda la base automáticamente al abrir y antes de cada importación, en
`datos\respaldos\`, conservando las **5 copias más recientes**.

Para restaurar:

1. Cierra SISPRU.
2. Elimina `datos\sispru.sqlite-wal` y `datos\sispru.sqlite-shm` si existen.
3. Copia el respaldo elegido como `datos\sispru.sqlite`.
4. Abre SISPRU y comprueba tus proyectos.

> No borres los archivos `-wal`/`-shm`: sin ese paso, SQLite puede mezclar el
> diario antiguo con la base restaurada.

## 10. Problemas frecuentes

| Síntoma | Qué hacer |
|---|---|
| No abre la aplicación | Ejecuta `verificar.ps1`; revisa que exista `C:\entornos\SISPRU` |
| «database is locked» | Cierra otra instancia de SISPRU; espera unos segundos |
| La importación se rechaza | Lee el aviso: indica la hoja, la columna o la fila exacta |
| El PDF no muestra el logo | La ruta del logo es relativa a `C:\Proyectos\SISPRU` y el archivo debe existir |
| `Ctrl+S` no guarda | Estás en datos de ejemplo: edita algo o usa **Usar datos de ejemplo como reales** |
| Cambié de proyecto y faltan datos | Cada proyecto tiene sus propios datos; cambia de proyecto en la pestaña 1 |
| Una celda se pintó de rojo | El valor no es numérico o es negativo; pasa el cursor para ver el motivo y corrígelo |

## 11. Limitaciones conocidas

- Un solo usuario a la vez sobre la base local (SQLite).
- Excel exportado sin fórmulas nativas ni protección de hojas.
- El formato antiguo de importación no valida fila por fila.
- Las cifras del cronograma se recalculan al abrir; no se guardan fechas, sino
  duraciones y precedencias.

## 12. Verificación antes de una entrega

```powershell
C:\Proyectos\SISPRU\verificar.ps1
```

Debe terminar en **«RESULTADO: todo en verde»** e imprimir cuántos pasos de
`PENDIENTES_USUARIO.md` siguen abiertos.
