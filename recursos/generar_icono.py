"""Genera los iconos de SISPRU (PNG e ICO) de forma reproducible.

Tres variantes, porque Windows distingue por forma el tipo de destino:

- ``sispru.ico``          aplicación (monograma sobre cuadrado azul)
- ``sispru_carpeta.ico``  carpeta del proyecto (carpeta ámbar)
- ``sispru_entorno.ico``  entorno de desarrollo (terminal)

Uso:
    C:\\entornos\\SISPRU\\Scripts\\python.exe recursos\\generar_icono.py
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

AZUL = (31, 78, 120, 255)
AZUL_PROFUNDO = (20, 54, 86, 255)
AMBAR = (232, 163, 61, 255)
AMBAR_OSCURO = (198, 132, 38, 255)
AMBAR_CLARO = (246, 193, 112, 255)
BLANCO = (255, 255, 255, 255)
GRIS_OSCURO = (45, 45, 48, 255)
GRIS_MEDIO = (70, 70, 74, 255)

DIRECTORIO = Path(__file__).resolve().parent
LADO_MAESTRO = 1024
TAMANOS_PNG = (1024, 256, 128, 64, 48, 32, 16)
TAMANOS_ICO = (16, 24, 32, 48, 64, 128, 256)


def _fuente(tamano: int, monoespaciada: bool = False) -> ImageFont.ImageFont:
    """Carga una tipografía del sistema, con reserva segura."""
    nombres = (
        ("consolab.ttf", "consola.ttf")
        if monoespaciada
        else ("segoeuib.ttf", "arialbd.ttf", "calibrib.ttf")
    )
    for nombre in nombres:
        ruta = Path("C:/Windows/Fonts") / nombre
        if ruta.exists():
            return ImageFont.truetype(str(ruta), tamano)
    return ImageFont.load_default()


def _centrar_texto(
    dibujo: ImageDraw.ImageDraw,
    texto: str,
    fuente: ImageFont.ImageFont,
    caja: tuple[int, int, int, int],
    color: tuple[int, int, int, int],
) -> None:
    """Dibuja el texto centrado dentro de la caja indicada."""
    x0, y0, x1, y1 = caja
    limites = dibujo.textbbox((0, 0), texto, font=fuente)
    ancho = limites[2] - limites[0]
    alto = limites[3] - limites[1]
    dibujo.text(
        (x0 + (x1 - x0 - ancho) // 2 - limites[0], y0 + (y1 - y0 - alto) // 2 - limites[1]),
        texto,
        font=fuente,
        fill=color,
    )


def _dibujar_aplicacion(lado: int = LADO_MAESTRO) -> Image.Image:
    """Monograma «S» blanco sobre cuadrado azul con barra ámbar."""
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)

    margen = int(lado * 0.05)
    dibujo.rounded_rectangle(
        [margen, margen, lado - margen, lado - margen],
        radius=int(lado * 0.20),
        fill=AZUL,
    )
    dibujo.rounded_rectangle(
        [margen, int(lado * 0.74), lado - margen, lado - margen],
        radius=int(lado * 0.20),
        fill=AZUL_PROFUNDO,
    )
    dibujo.rectangle(
        [margen, int(lado * 0.74), lado - margen, int(lado * 0.86)],
        fill=AZUL_PROFUNDO,
    )

    _centrar_texto(
        dibujo,
        "S",
        _fuente(int(lado * 0.60)),
        (0, int(lado * 0.14), lado, int(lado * 0.80)),
        BLANCO,
    )

    barra_ancho = int(lado * 0.40)
    barra_alto = int(lado * 0.055)
    dibujo.rounded_rectangle(
        [
            (lado - barra_ancho) // 2,
            int(lado * 0.80),
            (lado + barra_ancho) // 2,
            int(lado * 0.80) + barra_alto,
        ],
        radius=barra_alto // 2,
        fill=AMBAR,
    )
    return imagen


def _dibujar_carpeta(lado: int = LADO_MAESTRO) -> Image.Image:
    """Carpeta ámbar con el monograma, para el acceso a la carpeta del proyecto."""
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)
    margen = int(lado * 0.06)

    # Pestaña superior izquierda.
    dibujo.rounded_rectangle(
        [margen, int(lado * 0.20), int(lado * 0.52), int(lado * 0.42)],
        radius=int(lado * 0.06),
        fill=AMBAR_OSCURO,
    )
    # Cuerpo de la carpeta.
    dibujo.rounded_rectangle(
        [margen, int(lado * 0.30), lado - margen, lado - margen],
        radius=int(lado * 0.09),
        fill=AMBAR,
    )
    # Filete superior que sugiere el doblez.
    dibujo.rectangle(
        [margen, int(lado * 0.30), lado - margen, int(lado * 0.35)],
        fill=AMBAR_CLARO,
    )
    _centrar_texto(
        dibujo,
        "S",
        _fuente(int(lado * 0.34)),
        (0, int(lado * 0.36), lado, int(lado * 0.94)),
        AZUL,
    )
    return imagen


def _dibujar_entorno(lado: int = LADO_MAESTRO) -> Image.Image:
    """Ventana de terminal con el indicador «>_», para el entorno de desarrollo."""
    imagen = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    dibujo = ImageDraw.Draw(imagen)
    margen = int(lado * 0.05)

    dibujo.rounded_rectangle(
        [margen, margen, lado - margen, lado - margen],
        radius=int(lado * 0.20),
        fill=GRIS_OSCURO,
    )
    # Barra de título con tres puntos.
    dibujo.rounded_rectangle(
        [margen, margen, lado - margen, int(lado * 0.26)],
        radius=int(lado * 0.20),
        fill=GRIS_MEDIO,
    )
    dibujo.rectangle(
        [margen, int(lado * 0.18), lado - margen, int(lado * 0.26)],
        fill=GRIS_MEDIO,
    )
    for indice in range(3):
        centro_x = int(lado * (0.16 + indice * 0.09))
        centro_y = int(lado * 0.16)
        radio = int(lado * 0.022)
        dibujo.ellipse(
            [centro_x - radio, centro_y - radio, centro_x + radio, centro_y + radio],
            fill=AMBAR_CLARO if indice == 0 else (150, 150, 154, 255),
        )

    fuente = _fuente(int(lado * 0.40), monoespaciada=True)
    dibujo.text((int(lado * 0.18), int(lado * 0.40)), ">", font=fuente, fill=AMBAR)
    dibujo.rectangle(
        [int(lado * 0.46), int(lado * 0.68), int(lado * 0.74), int(lado * 0.72)],
        fill=BLANCO,
    )
    return imagen


VARIANTES = {
    "sispru": _dibujar_aplicacion,
    "sispru_carpeta": _dibujar_carpeta,
    "sispru_entorno": _dibujar_entorno,
}


def main() -> int:
    """Escribe las tres variantes en PNG e ICO."""
    for nombre, generador in VARIANTES.items():
        maestro = generador()
        for tamano in TAMANOS_PNG:
            sufijo = "" if tamano == 1024 else f"_{tamano}"
            destino = DIRECTORIO / f"icono_{nombre}{sufijo}.png"
            maestro.resize((tamano, tamano), Image.LANCZOS).save(destino, format="PNG")
        ruta_ico = DIRECTORIO / f"{nombre}.ico"
        maestro.save(ruta_ico, format="ICO", sizes=[(t, t) for t in TAMANOS_ICO])
        print(f"{nombre}: PNG {len(TAMANOS_PNG)} tamaños + ICO -> {ruta_ico.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
