# Plantillas de reportes

## Cómo activarlas

Los generadores buscan dos archivos **opcionales** en esta carpeta:

| Archivo | Efecto si existe |
|---|---|
| `membrete.json` | Hoja membretada en los PDF (logo, entidad, datos y firmas) y encabezado/pie de impresión en los Excel |
| `estilos_excel.json` | Colores, fuente y formatos numéricos de los libros exportados |

Se entregan ejemplos (`membrete.ejemplo.json`, `estilos_excel.ejemplo.json`) con
valores de relleno. **Mientras no copies el ejemplo a su nombre definitivo, los
reportes salen exactamente como antes**: la función es aditiva y sin
configuración no impone ninguna identidad.

```powershell
Copy-Item recursos\plantillas\membrete.ejemplo.json       recursos\plantillas\membrete.json
Copy-Item recursos\plantillas\estilos_excel.ejemplo.json  recursos\plantillas\estilos_excel.json
```

Después edita los valores. Para el logo, indica una ruta relativa a la raíz del
proyecto, por ejemplo `"logo": "recursos/plantillas/logo_entidad.png"`. Si el
archivo no existe, el PDF se genera sin logo en lugar de fallar.

## Membrete (`membrete.json`)

| Campo | Uso |
|---|---|
| `entidad` | Nombre de la institución en la banda superior |
| `ruc`, `direccion`, `telefono`, `email` | Línea de detalle bajo la entidad |
| `logo` | Imagen opcional (PNG/JPG) |
| `pie` | Texto del pie de página |
| `firmas` | Lista de `{rol, nombre, cargo}`; solo el reporte de presupuesto las imprime |

## Tema Excel (`estilos_excel.json`)

| Campo | Uso |
|---|---|
| `color_primario` | Encabezados de tabla y títulos |
| `color_secundario` | Filas de capítulo |
| `color_total` | Fila de totales |
| `color_borde` | Bordes de celda |
| `fuente`, `tamano_titulo` | Tipografía de los libros |
| `moneda`, `cantidad` | Formatos numéricos (`#,##0.00`, `#,##0.0000`) |

El tema se lee al iniciar la aplicación: tras editar el JSON, reinicia SISPRU
para verlo aplicado.

## Estructura del membrete en PDF

La banda superior se dibuja en el margen ampliado de cada página (el contenido
no se solapa) y el pie muestra el texto configurado y «SISPRU · Página N». Con
`membrete.json` ausente, los PDF conservan su encabezado y numeración actuales.
