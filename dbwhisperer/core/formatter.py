"""Formateo de resultados en el terminal con rich."""

from __future__ import annotations

from rich.console import Console
from rich.syntax import Syntax
from rich.table import Table as RichTable

from dbwhisperer.core.executor import ExecutionResult

# Nº máximo de filas a mostrar en pantalla; el resto se resume
DEFAULT_MAX_ROWS = 50


def print_sql(sql: str, console: Console | None = None) -> None:
    """Imprime el SQL con sintaxis coloreada."""
    console = console or Console()
    syntax = Syntax(sql, "sql", theme="monokai", background_color="default", word_wrap=True)
    console.print()
    console.print(syntax)
    console.print()


def format_result(
    result: ExecutionResult,
    *,
    max_rows: int = DEFAULT_MAX_ROWS,
    console: Console | None = None,
) -> None:
    """Imprime el resultado como tabla en el terminal."""
    console = console or Console()

    if not result.columns:
        console.print("[dim](sin columnas devueltas)[/dim]")
        return

    if not result.rows:
        console.print("[yellow]Sin resultados.[/yellow]")
        return

    table = RichTable(
        show_header=True,
        header_style="bold cyan",
        row_styles=["", "dim"],  # alternancia sutil
        expand=False,
    )

    for col in result.columns:
        table.add_column(str(col), overflow="fold")

    displayed = result.rows[:max_rows]
    for row in displayed:
        table.add_row(*[_stringify(c) for c in row])

    console.print(table)

    if result.row_count > max_rows:
        console.print(
            f"[dim]Mostrando {max_rows} de {result.row_count} filas. "
            f"Usa --limit para ajustar.[/dim]"
        )
    else:
        plural = "filas" if result.row_count != 1 else "fila"
        console.print(f"[dim]{result.row_count} {plural}.[/dim]")


def _stringify(value: object) -> str:
    if value is None:
        return "[dim]NULL[/dim]"
    return str(value)
