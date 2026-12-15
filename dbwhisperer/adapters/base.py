"""Interfaz base que todo adapter de BBDD debe implementar."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Column:
    name: str
    type: str
    nullable: bool = True
    primary_key: bool = False


@dataclass(frozen=True)
class Table:
    name: str
    columns: list[Column]

    def to_ddl(self) -> str:
        """Representación tipo DDL para pasar al LLM."""
        cols = []
        for c in self.columns:
            parts = [c.name, c.type]
            if c.primary_key:
                parts.append("PRIMARY KEY")
            if not c.nullable and not c.primary_key:
                parts.append("NOT NULL")
            cols.append("  " + " ".join(parts))
        return f"CREATE TABLE {self.name} (\n" + ",\n".join(cols) + "\n);"


@dataclass(frozen=True)
class Schema:
    """Esquema completo de una base de datos."""

    tables: list[Table]

    def to_ddl(self) -> str:
        """Todo el esquema como bloque DDL, listo para meter en un prompt."""
        return "\n\n".join(t.to_ddl() for t in self.tables)


class DBAdapter(ABC):
    """Contrato que todos los motores de BBDD deben cumplir."""

    def __init__(self, connection_string: str) -> None:
        self.connection_string = connection_string

    @abstractmethod
    def connect(self) -> None:
        """Establece la conexión. Lanza si falla."""

    @abstractmethod
    def close(self) -> None:
        """Cierra la conexión."""

    @abstractmethod
    def get_schema(self) -> Schema:
        """Introspecciona y devuelve el esquema completo."""

    @abstractmethod
    def execute(self, sql: str) -> tuple[list[str], list[tuple]]:
        """Ejecuta un SELECT.

        Devuelve (nombres_columnas, filas).
        """

    @abstractmethod
    def dialect(self) -> str:
        """Nombre del dialecto SQL — se pasa al prompt del LLM.

        Valores: 'sqlite', 'firebird', 'postgresql', ...
        """

    # Context manager para uso cómodo
    def __enter__(self) -> DBAdapter:
        self.connect()
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()
