"""Ejecución segura de SQL contra la BBDD."""

from __future__ import annotations

from dataclasses import dataclass

from dbwhisperer.adapters.base import DBAdapter
from dbwhisperer.safety import enforce_safety


@dataclass(frozen=True)
class ExecutionResult:
    sql: str
    columns: list[str]
    rows: list[tuple]

    @property
    def row_count(self) -> int:
        return len(self.rows)


def execute_query(adapter: DBAdapter, sql: str) -> ExecutionResult:
    """Valida y ejecuta un SQL contra el adapter.

    Lanza `UnsafeQueryError` si el SQL contiene operaciones no permitidas.
    """
    enforce_safety(sql)
    columns, rows = adapter.execute(sql)
    return ExecutionResult(sql=sql, columns=columns, rows=rows)
