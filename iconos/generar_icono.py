"""Genera los iconos de SISPRU con el lenguaje visual del ecosistema RSA.

Estructura propia, sin depender de otros proyectos: esta carpeta es el almacén
canónico de los iconos de SISPRU.

Estilo: insignia cuadrada redondeada, borde grueso de color, interior oscuro,
pictograma plano y etiqueta en mayúsculas. `dir_sispru` añade la carpeta dorada;
`sispru_entorno`, una placa de código.

El pictograma combina obra civil (edificio), electricidad (rayo) y
telecomunicaciones (ondas), porque SISPRU cubre ingeniería en general.
"""

from __future__ import annotations

import struct
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

DIRECTORIO = Path(__file__).resolve().parent
LIENZO = 1024
TAMANOS_PNG = (16, 24, 32, 48, 64, 128, 256, 512, 1024)
TAMANOS_ICO = (16, 24, 32, 48, 64, 128, 256)
TAMANOS_CON_ETIQUETA = 64
VARIANTES = ("sispru", "dir_sispru", "sispru_entorno")

FONDO = (15, 23, 42, 255)
BLANCO = (248, 250, 252, 255)
AMBAR = (251, 191, 36, 255)
NARANJA = (242, 140, 40, 255)
VERDE_AZUL = (20, 184, 166, 255)
GRIS_PLACA = (31, 41, 55, 255)
CIAN = (34, 211, 238, 255)

FUENTES = (
    Path(r"C:\Windows\Fonts\arialbd.ttf"),
    Path(r"C:\Windows\Fonts\segoeuib.ttf"),
    Path(r"C:\Windows\Fonts\calibrib.ttf"),
)


def _fuente(tamano: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for ruta in FUENTES:
        if ruta.exists():
            return ImageFont.truetype(str(ruta), tamano)
    return ImageFont.load_default()


def _insignia(color: tuple[int, int, int, int]) -> Image.Image:
    """Dibuja la base con sombra, borde de color e interior oscuro."""
    imagen = Image.new("RGBA", (LIENZO, LIENZO), (0, 0, 0, 0))

    sombra = Image.new("RGBA", (LIENZO, LIENZO), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).rounded_rectangle(
        (70, 96, 954, 980), radius=220, fill=(0, 0, 0, 110)
    )
    imagen = Image.alpha_composite(imagen, sombra.filter(ImageFilter.GaussianBlur(22)))

    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle((56, 56, 968, 968), radius=232, fill=color)
    dibujo.rounded_rectangle((112, 112, 912, 912), radius=190, fill=FONDO)
    dibujo.rounded_rectangle(
        (128, 128, 896, 896), radius=176, outline=(255, 255, 255, 40), width=8
    )
    return imagen


def _pictograma(imagen: Image.Image) -> None:
    """Edificio, rayo y ondas: obra civil, electricidad y telecomunicaciones."""
    dibujo = ImageDraw.Draw(imagen)

    for radio in (78, 140, 202):
        dibujo.arc(
            (700 - radio, 300 - radio, 700 + radio, 300 + radio),
            start=-62,
            end=62,
            fill=(255, 255, 255, 210),
            width=24,
        )

    dibujo.rounded_rectangle((210, 340, 430, 700), radius=18, fill=BLANCO)
    dibujo.rectangle((210, 680, 430, 700), fill=(226, 232, 240, 255))
    for fila in range(4):
        for columna in range(3):
            x0 = 246 + columna * 60
            y0 = 380 + fila * 74
            dibujo.rounded_rectangle((x0, y0, x0 + 38, y0 + 46), radius=6, fill=FONDO)
    dibujo.rectangle((300, 250, 340, 340), fill=BLANCO)

    rayo = [
        (556, 300),
        (742, 300),
        (652, 478),
        (748, 478),
        (520, 760),
        (592, 540),
        (492, 540),
    ]
    dibujo.polygon(rayo, fill=AMBAR)
    dibujo.line(rayo + [rayo[0]], fill=(255, 255, 255, 90), width=6, joint="curve")


def _etiqueta(imagen: Image.Image, texto: str = "SISPRU") -> None:
    dibujo = ImageDraw.Draw(imagen)
    fuente = _fuente(132)
    caja = dibujo.textbbox((0, 0), texto, font=fuente)
    ancho = caja[2] - caja[0]
    alto = caja[3] - caja[1]
    x = (LIENZO - ancho) // 2 - caja[0]
    y = 742 + (150 - alto) // 2 - caja[1]
    dibujo.text((x, y), texto, font=fuente, fill=BLANCO)


def _placa_carpeta(imagen: Image.Image) -> None:
    """Carpeta dorada arriba a la derecha, como en los iconos `dir_*` de la suite."""
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle(
        (612, 74, 998, 360), radius=64, fill=GRIS_PLACA, outline=BLANCO, width=18
    )
    dibujo.rounded_rectangle((666, 168, 944, 316), radius=18, fill=AMBAR)
    dibujo.rounded_rectangle((666, 132, 810, 190), radius=16, fill=AMBAR)
    dibujo.rectangle((666, 176, 944, 196), fill=(0, 0, 0, 40))


def _placa_entorno(imagen: Image.Image) -> None:
    """Placa de código para el acceso del entorno de desarrollo."""
    dibujo = ImageDraw.Draw(imagen)
    dibujo.rounded_rectangle(
        (612, 74, 998, 330), radius=64, fill=GRIS_PLACA, outline=BLANCO, width=18
    )
    fuente = _fuente(150)
    caja = dibujo.textbbox((0, 0), ">_", font=fuente)
    ancho = caja[2] - caja[0]
    alto = caja[3] - caja[1]
    dibujo.text(
        ((612 + 998 - ancho) // 2 - caja[0], (74 + 330 - alto) // 2 - caja[1]),
        ">_",
        font=fuente,
        fill=CIAN,
    )


def _componer(variante: str, con_etiqueta: bool = True) -> Image.Image:
    colores = {"sispru": NARANJA, "dir_sispru": NARANJA, "sispru_entorno": VERDE_AZUL}
    imagen = _insignia(colores[variante])
    _pictograma(imagen)
    if variante == "dir_sispru":
        _placa_carpeta(imagen)
    elif variante == "sispru_entorno":
        _placa_entorno(imagen)
    if con_etiqueta:
        _etiqueta(imagen)
    return imagen


def _imagen_para_tamano(variante: str, tamano: int) -> Image.Image:
    maestra = _componer(variante, con_etiqueta=tamano >= TAMANOS_CON_ETIQUETA)
    return maestra.resize((tamano, tamano), Image.LANCZOS)


def _guardar_ico(variante: str, destino: Path) -> None:
    """Escribe un .ico con cada tamaño renderizado por separado (PNG dentro de ICO)."""
    imagenes = [
        _imagen_para_tamano(variante, tamano).convert("RGBA")
        for tamano in TAMANOS_ICO
    ]
    datos = []
    for imagen in imagenes:
        buffer = BytesIO()
        imagen.save(buffer, format="PNG")
        datos.append(buffer.getvalue())

    cabecera = struct.pack("<HHH", 0, 1, len(imagenes))
    entradas = b""
    desplazamiento = 6 + 16 * len(imagenes)
    for imagen, contenido in zip(imagenes, datos):
        lado = imagen.width
        ancho = 0 if lado >= 256 else lado
        alto = 0 if lado >= 256 else lado
        entradas += struct.pack(
            "<BBBBHHII", ancho, alto, 0, 0, 1, 32, len(contenido), desplazamiento
        )
        desplazamiento += len(contenido)

    destino.write_bytes(cabecera + entradas + b"".join(datos))


def generar() -> None:
    """Regenera los PNG por tamaño y los tres archivos .ico."""
    for variante in VARIANTES:
        for tamano in TAMANOS_PNG:
            imagen = _imagen_para_tamano(variante, tamano)
            sufijo = "" if tamano == 1024 else f"_{tamano}"
            imagen.save(DIRECTORIO / f"{variante}{sufijo}.png")

        _guardar_ico(variante, DIRECTORIO / f"{variante}.ico")


if __name__ == "__main__":
    generar()
    print("Iconos regenerados en", DIRECTORIO)
