"""Entorno de migraciones Alembic para SISPRU."""

from __future__ import annotations

import sys
from pathlib import Path

from alembic import context
from sqlalchemy import engine_from_config, pool

RAIZ = Path(__file__).resolve().parents[1]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.datos.modelos import BaseDeclarativa  # noqa: E402

config = context.config
target_metadata = BaseDeclarativa.metadata


def _configurar_contexto(conexion) -> None:
    context.configure(
        connection=conexion,
        target_metadata=target_metadata,
        compare_type=True,
    )


def run_migrations_offline() -> None:
    """Genera el SQL de las migraciones sin conectarse."""
    context.configure(
        url=config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Aplica las migraciones sobre una conexión real."""
    conexion_inyectada = config.attributes.get("connection")
    if conexion_inyectada is not None:
        _configurar_contexto(conexion_inyectada)
        with context.begin_transaction():
            context.run_migrations()
        return

    motor = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with motor.connect() as conexion:
        _configurar_contexto(conexion)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
