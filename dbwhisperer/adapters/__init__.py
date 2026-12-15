"""Adaptadores de base de datos.

Cada motor implementa la interfaz `DBAdapter`. Añadir un motor nuevo
requiere solo crear un módulo y registrarlo en `get_adapter`.
"""

from __future__ import annotations

from dbwhisperer.adapters.base import DBAdapter
from dbwhisperer.adapters.sqlite import SQLiteAdapter

__all__ = ["DBAdapter", "get_adapter"]


def get_adapter(connection_string: str) -> DBAdapter:
    """Devuelve el adapter correcto según el prefijo del connection string.

    Ejemplos:
        sqlite:///path/to/db.sqlite  -> SQLiteAdapter
        firebird://user:pw@host/db   -> FirebirdAdapter
    """
    if connection_string.startswith("sqlite://"):
        return SQLiteAdapter(connection_string)

    if connection_string.startswith("firebird://"):
        try:
            from dbwhisperer.adapters.firebird import FirebirdAdapter
        except ImportError as exc:
            raise RuntimeError(
                "El soporte para Firebird no está instalado.\n"
                "Instálalo con: pip install 'dbwhisperer[firebird]'"
            ) from exc
        return FirebirdAdapter(connection_string)

    raise ValueError(
        f"Connection string no reconocido: {connection_string!r}\n"
        f"Formatos soportados: sqlite://..., firebird://..."
    )
