# Recursos gráficos

## Iconos

Hay **tres variantes** porque Windows distingue por forma el tipo de destino de un
acceso directo: carpeta, entorno y aplicación. Usar el mismo icono en los tres
borra esa pista visual.

| Archivo | Forma | Se usa en |
|---|---|---|
| `sispru.ico` | Cuadrado azul con «S» y barra ámbar | Ventana de la aplicación y acceso **SISPRU (Aplicación)** |
| `sispru_carpeta.ico` | Carpeta ámbar con «S» en azul | Acceso **Carpeta SISPRU** |
| `sispru_entorno.ico` | Ventana de terminal con `>_` | Acceso **Entorno SISPRU (VS Code)** |

Cada uno incluye 16, 24, 32, 48, 64, 128 y 256 px. Los PNG acompañantes
(`icono_*.png`) sirven para revisión visual y para documentación.

### Diseño

- **Aplicación**: azul `#1F4E78` (el de los encabezados de los reportes),
  monograma «S» blanco y barra ámbar `#E8A33D` que evoca una regla de medición.
- **Carpeta**: carpeta ámbar con pestaña y filete claro; la «S» en azul mantiene
  la identidad sin parecer un icono de aplicación.
- **Entorno**: ventana gris oscuro con tres puntos de barra de título y el
  indicador de consola `>_`, en ámbar y blanco.

Las tres formas se comprobaron a 16 px, que es donde un diseño con detalle se
convierte en una mancha.

### Regeneración

```powershell
C:\entornos\SISPRU\Scripts\python.exe C:\Proyectos\SISPRU\recursos\generar_icono.py
```

Usa Pillow (incluido en el entorno oficial) y no necesita conexión ni recursos
externos: si no encuentra una tipografía del sistema, recurre a la de reserva.

### Vinculación

- **Ventana de la aplicación**: `src/aplicacion.py` carga `sispru.ico` al crear la
  ventana y al iniciar `QApplication`.
- **Accesos directos del escritorio** (`C:\Users\Administrador\Desktop\RSA_Programacion\6_SISPRU`):
  cada uno apunta a su variante. Un archivo `.bat` no puede llevar icono propio;
  el icono lo aporta el acceso directo que lo lanza.

Si el Explorador de Windows conserva el icono anterior en caché, se refresca al
volver a abrir la carpeta o al reiniciar el Explorador.
