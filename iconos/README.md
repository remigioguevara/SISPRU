# Iconos de SISPRU

Almacén propio de iconos, con la misma estructura que otros proyectos de la suite.
**Todos los iconos se referencian solo desde esta carpeta**; ningún acceso apunta
a otro proyecto.

## Variantes

| Archivo | Borde | Distintivo | Se usa en |
|---|---|---|---|
| `sispru.ico` | Naranja `#F28C28` | — | Ventana y acceso **SISPRU (Aplicación)** |
| `dir_sispru.ico` | Naranja | Carpeta dorada | Icono de la carpeta del proyecto y acceso **Carpeta SISPRU** |
| `sispru_entorno.ico` | Verde azulado `#14B8A6` | Placa `>_` | Acceso **Entorno SISPRU (VS Code)** |

Los nombres siguen la convención de la suite: `<programa>.ico` para aplicaciones y
`dir_<carpeta>.ico` para carpetas.

## Diseño

- **Pictograma**: edificio (obra civil), rayo (electricidad) y ondas
  (telecomunicaciones), porque SISPRU cubre ingeniería en general.
- **Etiqueta**: se omite por debajo de 64 px, donde solo aportaría ruido.
- Cada `.ico` incluye 16, 24, 32, 48, 64, 128 y 256 px **renderizados por
  separado**, no escalando uno grande.
- Lámina comparativa: `docs/diseno/iconos_sispru.png`.

## Regenerar

```powershell
C:\entornos\SISPRU\Scripts\python.exe C:\Proyectos\SISPRU\iconos\generar_icono.py
```

Genera los `.ico`, el PNG maestro `sispru.png` (1024 px) y las copias por tamaño.

## Aplicar al escritorio

```powershell
C:\Proyectos\SISPRU\iconos\configurar_iconos_y_accesos.ps1
```

Ese script:

1. Escribe `desktop.ini` en la raíz del proyecto para que la carpeta muestre
   `dir_sispru.ico` (mecanismo de carpetas de la suite).
2. Recrea los tres accesos de `Desktop\RSA_Programacion\6_SISPRU` apuntando a
   esta carpeta.
3. Refresca el Explorador.

`desktop.ini` está en `.gitignore`: es configuración del equipo, no del código.

## Vinculación en código

`src/aplicacion.py` carga `iconos/sispru.ico` al iniciar la aplicación y al crear
la ventana.
