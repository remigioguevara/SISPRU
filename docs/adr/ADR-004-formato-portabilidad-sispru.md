---
proyecto: SISPRU
tipo: adr
numero: 004
estado: Aprobado
fecha: 2026-12-05
decisores: [Agente, Usuario]
---

# ADR-004: Formato de portabilidad `.sispru`

## 1. Contexto

Un proyecto de SISPRU vive en una fila de SQLite con su presupuesto, cronograma,
fórmula y planillas repartidos en varias tablas. Para llevarlo a otro equipo,
respaldarlo por proyecto o enviarlo a un tercero no había mecanismo: copiar el
archivo `.sqlite` completo arrastra todos los proyectos y depende de rutas del
equipo de origen.

## 2. Decisión

Un archivo **JSON legible** con extensión `.sispru`, que contiene un solo proyecto
y declara el formato y la versión de esquema:

```json
{
  "formato": "sispru-proyecto",
  "version_formato": 1,
  "version_esquema": 2,
  "generado": "2026-12-05T09:18:00",
  "proyecto": { ... },
  "presupuesto": { "porcentaje_indirectos": "18.500000", "capitulos": [ ... ] },
  "cronograma": { "fecha_inicio": "2026-01-05", "actividades": [ ... ], "enlaces": [ ... ] },
  "formula": { "terminos": [ ... ], "coeficientes": [ ... ] },
  "planilla": { ... }
}
```

Reglas:

1. Los `Decimal` se serializan como **texto** (no como número JSON) para no perder
   exactitud al pasar por coma flotante.
2. La importación **valida formato y versión antes de escribir**. Una versión
   distinta se rechaza con mensaje explícito.
3. Todo el contenido se transforma en memoria antes de la primera escritura; si
   algo falla a mitad, el proyecto recién creado se elimina.
4. El identificador del proyecto importado se hace único con sufijos `-2`, `-3`.

## 3. Alternativas descartadas

- **Copiar el archivo SQLite completo**: arrastra todos los proyectos, conserva
  rutas y tamaños innecesarios, y mezclar dos bases exige cirugía manual.
- **ZIP con la base dentro**: binario opaco, difícil de inspeccionar y de
  versionar, y el mismo problema de proyectos múltiples.
- **CSV por tabla**: legible pero sin estructura jerárquica ni metadatos, y muy
  propenso a errores de recomposición.

## 4. Consecuencias

- **Positivas**: el archivo se puede abrir, revisar y comparar con cualquier
  editor de texto; no depende de rutas; viaja un proyecto, no una base.
- **Negativas**: el archivo no incluye catálogos de precios ni índices INEC
  completos (son datos de la base, no del proyecto); y su tamaño crece con el
  proyecto en texto, aunque de forma moderada.
- **Compatibilidad**: `version_formato` permite evolucionar el documento sin
  romper archivos antiguos; `version_esquema` protege contra importar en una base
  con estructura distinta.

## 5. Módulos afectados

- `src/datos/portabilidad.py`: exportación, lectura validada e importación.
- `src/aplicacion.py`: acciones **Exportar proyecto…** e **Importar proyecto…**.
- `pruebas/test_portabilidad.py`: ida y vuelta, versión, formato, JSON inválido y
  reversión a mitad.
