"""Pruebas del respaldo previo a importaciones (DT-12)."""

from __future__ import annotations

from pathlib import Path

import src.aplicacion as modulo_aplicacion
import src.ui.modulos.modulo_indices as modulo_indices
from src.aplicacion import VentanaPrincipalSispru
from src.datos.conexion import inicializar_base_datos
from src.ui.modulos.modulo_indices import ModuloIndicesWidget


class _SenalFalsa:
    """Sustituye a una señal Qt: solo necesita aceptar conexiones."""

    def connect(self, *_args, **_kwargs) -> None:
        return None


class _HiloFalso:
    """Sustituye a un QThread para no lanzar trabajo real en la prueba."""

    completado = _SenalFalsa()
    error = _SenalFalsa()

    def __init__(self, *_args, **_kwargs) -> None:
        pass

    def start(self) -> None:
        return None

    def isRunning(self) -> bool:  # noqa: N802 - nombre exigido por Qt
        return False

    def wait(self, *_args, **_kwargs) -> bool:
        return True


class _DialogoFalso:
    """Sustituye a QFileDialog devolviendo una ruta prefijada."""

    ruta: str = ""

    @staticmethod
    def getOpenFileName(*_args, **_kwargs):
        return _DialogoFalso.ruta, ""


def _respaldos(tmp_path: Path) -> list[Path]:
    return sorted((tmp_path / "datos" / "respaldos").glob("sispru_*.sqlite"))


def test_importacion_excel_deja_respaldo_previo(qtbot, tmp_path: Path, monkeypatch) -> None:
    """Antes de importar un Excel debe existir una copia de la base."""
    motor = inicializar_base_datos(tmp_path / "datos" / "sispru.sqlite")
    try:
        ventana = VentanaPrincipalSispru(motor=motor)
        qtbot.addWidget(ventana)

        archivo = tmp_path / "datos.xlsx"
        archivo.write_bytes(b"")
        _DialogoFalso.ruta = str(archivo)
        monkeypatch.setattr(modulo_aplicacion, "QFileDialog", _DialogoFalso)
        monkeypatch.setattr(modulo_aplicacion, "HiloTareaFondo", _HiloFalso)

        ventana._importar_desde_excel_dialogo()

        assert _respaldos(tmp_path), "No se creó respaldo antes de importar"
    finally:
        motor.dispose()


def test_importacion_de_indices_pro_deja_respaldo_previo(
    qtbot, tmp_path: Path, monkeypatch
) -> None:
    """La migración de .pro también debe respaldar antes de escribir."""
    motor = inicializar_base_datos(tmp_path / "datos" / "sispru.sqlite")
    try:
        modulo = ModuloIndicesWidget(motor)
        qtbot.addWidget(modulo)

        monkeypatch.setattr(modulo_indices, "HiloMigracionIndices", _HiloFalso)
        modulo.importar_archivo_pro(tmp_path / "Indices.pro")

        assert _respaldos(tmp_path), "No se creó respaldo antes de migrar"
    finally:
        motor.dispose()
