"""Etiquetas descriptivas de los grupos de recursos de un APU.

Los códigos ``EQ``, ``MO``, ``MAT``, ``TR`` y ``SUB`` son la **identidad** que se
guarda en la base y que usa el motor de cálculo. Las etiquetas de este módulo
son solo para mostrar al usuario (pantallas, reportes, plantillas) y **nunca
deben persistirse**: al leer de la base se sigue trabajando con el código.
"""

from __future__ import annotations

ETIQUETAS_GRUPO: dict[str, str] = {
    "EQ": "Equipo",
    "MO": "Mano de obra",
    "MAT": "Materiales",
    "TR": "Transporte",
    "SUB": "Subanálisis",
}

GRUPOS: tuple[str, ...] = tuple(ETIQUETAS_GRUPO)


def etiqueta_grupo(codigo: str | None) -> str:
    """Devuelve la etiqueta legible de un grupo.

    Si el valor no se reconoce (por ejemplo un texto libre heredado), se devuelve
    tal cual para no ocultar información.
    """
    if not codigo:
        return ""
    return ETIQUETAS_GRUPO.get(codigo.strip().upper(), codigo)


def codigo_grupo(valor: str | None) -> str | None:
    """Convierte un código o una etiqueta al código canónico.

    Acepta ``"MAT"``, ``"Materiales"`` o ``"materiales"``. Devuelve ``None`` si no
    reconoce el valor, para que quien llame decida si avisa o aplica un valor por
    defecto.
    """
    if not valor:
        return None
    texto = valor.strip()
    if texto.upper() in ETIQUETAS_GRUPO:
        return texto.upper()
    minusculas = texto.lower()
    for codigo, etiqueta in ETIQUETAS_GRUPO.items():
        if minusculas == etiqueta.lower():
            return codigo
    return None
