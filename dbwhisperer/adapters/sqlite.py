"""Adapter para SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from dbwhisperer.adapters.base import Column, DBAdapter, Schema, Table


class SQLiteAdapter(DBAdapter):
    """Adapter para bases de datos SQLite locales."""

    def __init__(self, connection_string: str) -> None:
        super().__init__(connection_string)
        # sqlite:///path/to/file.db -> /path/to/file.db
        # sqlite:///./relative.db -> ./relative.db
        prefix = "sqlite:///"
        if not connection_string.startswith(prefix):
            raise ValueError(
                f"SQLite connection string debe empezar por {prefix!r}: "
                f"{connection_string!r}"
            )
        self.db_path = connection_string[len(prefix):]
        self._conn: sqlite3.Connection | None = None

    def connect(self) -> None:
        path = Path(self.db_path).expanduser()
        if not path.exists():
            raise FileNotFoundError(
                f"No existe el archivo de BBDD: {path}\n"
                f"Si es una BBDD nueva, créala primero."
            )
        self._conn = sqlite3.connect(str(path))
        self._conn.row_factory = sqlite3.Row

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def dialect(self) -> str:
        return "sqlite"

    def get_schema(self) -> Schema:
        if self._conn is None:
            raise RuntimeError("Adapter no conectado. Llama a connect() primero.")

        cursor = self._conn.cursor()

        # Lista de tablas (excluye internas de sqlite)
        cursor.execute(
            "SELECT name FROM sqlite_master "
            "WHERE type='table' AND name NOT LIKE 'sqlite_%' "
            "ORDER BY name"
        )
        table_names = [row[0] for row in cursor.fetchall()]

        tables = []
        for tname in table_names:
            # PRAGMA table_info devuelve: cid, name, type, notnull, dflt_value, pk
            cursor.execute(f"PRAGMA table_info({tname})")
            columns = [
                Column(
                    name=row[1],
                    type=row[2] or "TEXT",
                    nullable=not bool(row[3]),
                    primary_key=bool(row[5]),
                )
                for row in cursor.fetchall()
            ]
            tables.append(Table(name=tname, columns=columns))

        return Schema(tables=tables)

    def execute(self, sql: str) -> tuple[list[str], list[tuple]]:
        if self._conn is None:
            raise RuntimeError("Adapter no conectado.")

        cursor = self._conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        column_names = (
            [desc[0] for desc in cursor.description] if cursor.description else []
        )
        # sqlite3.Row -> tuple para uniformidad con otros adapters
        return column_names, [tuple(row) for row in rows]
