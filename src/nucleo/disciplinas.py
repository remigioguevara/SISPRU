"""Reglas de presentación y validación suave por disciplina.

La disciplina es una clasificación de uso; aquí viven su nombre para reportes, la
norma aplicable y las unidades coherentes. La validación es **suave**: advierte,
nunca bloquea, porque un rubro puede usar una unidad atípica con justificación.
"""

from __future__ import annotations

NORMAS = {
    "CIVIL": "NEC (Norma Ecuatoriana de la Construcción)",
    "ELECTRICA": "NEC-SE-EL / ARCONEL",
    "TELECOM": "ARCOTEL / NEC",
}

UNIDADES_COHERENTES = {
    "CIVIL": {
        "m3", "m2", "m", "kg", "u", "und", "glb", "gl", "saco", "m3-km", "h", "pt", "punto"
    },
    "ELECTRICA": {
        "u", "und", "m", "ml", "glb", "gl", "h", "pt", "punto", "salida", "circuito"
    },
    "TELECOM": {
        "u", "und", "m", "ml", "glb", "gl", "h", "pt", "punto", "enlace"
    },
}


def raiz_disciplina(codigo: str) -> str:
    """Devuelve la disciplina madre de una ruta (``ELECTRICA.DISTRIBUCION``)."""
    return codigo.strip().upper().split(".", 1)[0]


def norma_de_disciplina(codigo: str) -> str:
    """Norma aplicable según la disciplina madre; vacío si no se reconoce."""
    return NORMAS.get(raiz_disciplina(codigo), "")


def unidades_coherentes(codigo: str) -> set[str]:
    """Unidades esperables para la disciplina; vacío si no se reconoce."""
    return UNIDADES_COHERENTES.get(raiz_disciplina(codigo), set())


def validar_unidad(disciplina: str, unidad: str) -> str | None:
    """Devuelve una advertencia si la unidad no es habitual, o ``None``.

    No bloquea: solo informa. Una unidad vacía o una disciplina desconocida no
    generan ruido.
    """
    limpia = unidad.strip().lower()
    if not limpia:
        return None
    esperadas = unidades_coherentes(disciplina)
    if not esperadas or limpia in esperadas:
        return None
    return (
        f"La unidad '{unidad.strip()}' no es habitual en "
        f"{raiz_disciplina(disciplina).capitalize()}. "
        "Se guardará igual; revise si es intencional."
    )
