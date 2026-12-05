# Semillas de rubros por disciplina

Rubros típicos para que un proyecto no arranque con el catálogo vacío. Se cargan
desde **Archivo → Cargar semillas de rubros…** o con `importar_semillas()`.

> **Los precios son ilustrativos** (USD, Ecuador). Sirven para estructurar el
> presupuesto; ajústalos con tu base real antes de usarlos en una oferta.

## Archivos

| Archivo | Disciplina | Rubros |
|---|---|---|
| `civil.json` | `CIVIL` | 10 |
| `electrica.json` | `ELECTRICA` | 10 |
| `telecom.json` | `TELECOM` | 10 |
| `comun.json` | `CIVIL`, `ELECTRICA`, `TELECOM` | 5 (pozo, desalojo, excavación, transporte, limpieza) |

## Formato

```json
{
  "disciplina": "CIVIL",
  "rubros": [
    {
      "codigo": "CIV-001",
      "descripcion": "Excavación a cielo abierto",
      "unidad": "m3",
      "componentes": [
        {
          "grupo": "MO",
          "codigo": "MO-PEON",
          "descripcion": "Peón",
          "unidad": "h",
          "cantidad": "0.80",
          "tarifa": "3.50",
          "rendimiento": "1",
          "modo": "DIRECTO"
        }
      ]
    }
  ]
}
```

- `grupo`: `EQ`, `MO`, `MAT`, `TR` o `SUB`.
- `modo`: `DIRECTO`, `FACTOR` o `HORARIO`.
- Para un rubro compartido, usa `"disciplinas": ["CIVIL", "ELECTRICA"]` en la raíz
  del archivo (como `comun.json`).
- La carga es **idempotente**: el mismo `codigo` actualiza el rubro, no lo duplica.

## Añadir una disciplina

Crea `recursos/semillas/<disciplina>.json` con su `disciplina` y sus rubros. No
hace falta tocar código: el cargador recorre todos los `.json` del directorio.
