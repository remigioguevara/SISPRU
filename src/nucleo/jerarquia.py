"""Recorrido único de la jerarquía de capítulos del presupuesto.

Los reportes PDF y Excel, y cualquier consumidor futuro, comparten esta función
en lugar de repetir su propia recursión: así el orden, la indentación y el
tratamiento de subcapítulos no pueden divergir entre salidas.
"""

from __future__ import annotations

from typing import Iterable, Iterator, Protocol


class _CapituloConHijos(Protocol):
    descripcion: str
    subcapitulos: list


def recorrer_capitulos(
    capitulos: Iterable[_CapituloConHijos], nivel: int = 0
) -> Iterator[tuple[int, _CapituloConHijos]]:
    """Recorre los capítulos en preorden cediendo ``(nivel, capítulo)``.

    Cede cada capítulo antes de descender a sus subcapítulos. El consumidor puede
    escribir la fila del capítulo y sus ítems al recibirlo, y el generador
    continuará con los hijos en la siguiente iteración.
    """
    for capitulo in capitulos:
        yield nivel, capitulo
        yield from recorrer_capitulos(capitulo.subcapitulos, nivel + 1)
