"""Tests del translator, con LLM mockeado para no gastar tokens."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from dbwhisperer.adapters import get_adapter
from dbwhisperer.core.translator import translate_question
from dbwhisperer.llm.client import _clean_sql


@pytest.fixture
def db(tmp_path: Path) -> Path:
    db_path = tmp_path / "test.db"
    conn = sqlite3.connect(db_path)
    conn.executescript(
        "CREATE TABLE productos (id INTEGER PRIMARY KEY, nombre TEXT, precio REAL);"
        "INSERT INTO productos (nombre, precio) VALUES ('A', 10), ('B', 20);"
    )
    conn.commit()
    conn.close()
    return db_path


def test_translate_question_uses_schema_and_dialect(db: Path) -> None:
    """El translator pasa el dialecto y el esquema al LLM."""
    adapter = get_adapter(f"sqlite:///{db}")
    mock_llm = MagicMock()
    mock_llm.translate.return_value = "SELECT * FROM productos"

    with adapter:
        result = translate_question(adapter, "listame los productos", llm=mock_llm)

    assert result == "SELECT * FROM productos"
    mock_llm.translate.assert_called_once()
    call_kwargs = mock_llm.translate.call_args.kwargs
    assert call_kwargs["dialect"] == "sqlite"
    assert "productos" in call_kwargs["schema_ddl"]
    assert call_kwargs["question"] == "listame los productos"


class TestCleanSQL:
    """El LLM a veces devuelve el SQL envuelto en markdown a pesar del prompt."""

    def test_plain_sql_unchanged(self) -> None:
        assert _clean_sql("SELECT 1") == "SELECT 1"

    def test_markdown_fences_removed(self) -> None:
        raw = "```sql\nSELECT 1\n```"
        assert _clean_sql(raw) == "SELECT 1"

    def test_markdown_without_lang_removed(self) -> None:
        raw = "```\nSELECT * FROM productos\n```"
        assert _clean_sql(raw) == "SELECT * FROM productos"

    def test_whitespace_stripped(self) -> None:
        assert _clean_sql("   SELECT 1   ") == "SELECT 1"
