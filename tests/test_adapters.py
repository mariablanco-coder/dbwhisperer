"""Tests para el adapter de SQLite."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from dbwhisperer.adapters import get_adapter
from dbwhisperer.adapters.sqlite import SQLiteAdapter


@pytest.fixture
def temp_db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        """
        CREATE TABLE usuarios (
            id INTEGER PRIMARY KEY,
            nombre TEXT NOT NULL,
            email TEXT
        );
        CREATE TABLE posts (
            id INTEGER PRIMARY KEY,
            usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
            titulo TEXT NOT NULL
        );
        INSERT INTO usuarios (nombre, email) VALUES ('Alice', 'alice@x.com');
        INSERT INTO usuarios (nombre, email) VALUES ('Bob', 'bob@x.com');
        INSERT INTO posts (usuario_id, titulo) VALUES (1, 'Hola');
        INSERT INTO posts (usuario_id, titulo) VALUES (1, 'Adiós');
        INSERT INTO posts (usuario_id, titulo) VALUES (2, 'Test');
        """
    )
    conn.commit()
    conn.close()
    return db_path


def test_get_adapter_returns_sqlite(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    assert isinstance(adapter, SQLiteAdapter)


def test_get_adapter_unknown_scheme_raises() -> None:
    with pytest.raises(ValueError, match="no reconocido"):
        get_adapter("mysql://foo")


def test_connect_missing_file_raises(tmp_path: Path) -> None:
    adapter = get_adapter(f"sqlite:///{tmp_path / 'noexiste.db'}")
    with pytest.raises(FileNotFoundError):
        adapter.connect()


def test_schema_extraction(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    with adapter:
        schema = adapter.get_schema()

    table_names = {t.name for t in schema.tables}
    assert table_names == {"usuarios", "posts"}

    usuarios = next(t for t in schema.tables if t.name == "usuarios")
    col_names = {c.name for c in usuarios.columns}
    assert col_names == {"id", "nombre", "email"}

    id_col = next(c for c in usuarios.columns if c.name == "id")
    assert id_col.primary_key


def test_schema_to_ddl_contains_create_table(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    with adapter:
        ddl = adapter.get_schema().to_ddl()

    assert "CREATE TABLE usuarios" in ddl
    assert "CREATE TABLE posts" in ddl


def test_execute_select(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    with adapter:
        cols, rows = adapter.execute("SELECT nombre FROM usuarios ORDER BY id")

    assert cols == ["nombre"]
    assert rows == [("Alice",), ("Bob",)]


def test_execute_join(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    with adapter:
        cols, rows = adapter.execute(
            "SELECT u.nombre, COUNT(p.id) FROM usuarios u "
            "LEFT JOIN posts p ON p.usuario_id = u.id "
            "GROUP BY u.id ORDER BY u.id"
        )

    assert len(rows) == 2
    assert rows[0][0] == "Alice"
    assert rows[0][1] == 2
    assert rows[1][0] == "Bob"
    assert rows[1][1] == 1


def test_dialect(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    assert adapter.dialect() == "sqlite"


def test_context_manager_closes(temp_db: Path) -> None:
    adapter = get_adapter(f"sqlite:///{temp_db}")
    with adapter:
        adapter.get_schema()
    # Después del with, la conexión está cerrada
    assert adapter._conn is None
