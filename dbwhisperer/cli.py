"""Command-line interface de dbwhisperer.

Uso:
    dbw connect sqlite:///examples/demo.db
    dbw ask "cuántos productos vendimos en marzo?"
    dbw ask "top 5 clientes por ingresos" --show-sql
    dbw ask "productos sin stock" --dry-run
    dbw schema
"""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console

from dbwhisperer import __version__
from dbwhisperer.adapters import get_adapter
from dbwhisperer.config import STATE_DIR, STATE_FILE
from dbwhisperer.core import execute_query, format_result, translate_question
from dbwhisperer.core.formatter import print_sql
from dbwhisperer.llm import LLMClient
from dbwhisperer.safety import UnsafeQueryError

app = typer.Typer(
    name="dbw",
    help="Talk to your SQL database in natural language. Powered by Claude.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
)

console = Console()
err_console = Console(stderr=True)


# --------------------------------------------------------------------------- #
# Estado persistente entre invocaciones                                       #
# --------------------------------------------------------------------------- #

def _save_connection(connection_string: str) -> None:
    STATE_DIR.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps({"connection_string": connection_string}))


def _load_connection() -> str | None:
    if not STATE_FILE.exists():
        return None
    try:
        data = json.loads(STATE_FILE.read_text())
        return data.get("connection_string")
    except (json.JSONDecodeError, OSError):
        return None


def _require_connection() -> str:
    conn = _load_connection()
    if not conn:
        err_console.print(
            "[red]No hay ninguna BBDD conectada.[/red]\n"
            "Conéctate primero con:  [bold]dbw connect <connection_string>[/bold]"
        )
        raise typer.Exit(code=1)
    return conn


# --------------------------------------------------------------------------- #
# Comandos                                                                     #
# --------------------------------------------------------------------------- #

@app.command()
def connect(
    connection_string: str = typer.Argument(
        ...,
        help="Connection string. Ej: sqlite:///path/to/db.sqlite",
    ),
) -> None:
    """Conecta a una base de datos y guarda la conexión para siguientes comandos."""
    try:
        adapter = get_adapter(connection_string)
        with adapter:
            schema = adapter.get_schema()
    except Exception as exc:  # pragma: no cover - errores dependen del entorno
        err_console.print(f"[red]No se pudo conectar:[/red] {exc}")
        raise typer.Exit(code=1) from exc

    _save_connection(connection_string)
    console.print(
        f"[green]Conectado.[/green] Dialecto: [bold]{adapter.dialect()}[/bold]. "
        f"[bold]{len(schema.tables)}[/bold] tablas detectadas."
    )


@app.command()
def ask(
    question: str = typer.Argument(..., help="Pregunta en lenguaje natural."),
    dry_run: bool = typer.Option(
        False, "--dry-run", "-n",
        help="Solo muestra el SQL generado, sin ejecutarlo.",
    ),
    show_sql: bool = typer.Option(
        False, "--show-sql", "-s",
        help="Muestra el SQL generado antes de ejecutarlo.",
    ),
    limit: int = typer.Option(
        50, "--limit", "-l", help="Máximo de filas a mostrar en pantalla."
    ),
) -> None:
    """Traduce la pregunta a SQL y la ejecuta directamente.

    Por defecto solo se muestra la tabla resultado. Usa --show-sql para
    ver el SQL antes de ejecutar, o --dry-run para verlo sin ejecutar.
    """
    connection_string = _require_connection()

    adapter = get_adapter(connection_string)
    try:
        with adapter:
            # 1. Traducir NL -> SQL
            with console.status("[cyan]Pensando…[/cyan]", spinner="dots"):
                sql = translate_question(adapter, question)

            # Modo --dry-run: mostrar SQL y salir
            if dry_run:
                print_sql(sql)
                console.print("[dim]--dry-run: no ejecutado.[/dim]")
                return

            # Modo --show-sql: mostrar SQL y luego ejecutar
            if show_sql:
                print_sql(sql)

            # 2. Ejecutar con guardrails
            try:
                result = execute_query(adapter, sql)
            except UnsafeQueryError as exc:
                err_console.print(
                    f"[red]Consulta bloqueada por seguridad:[/red] {exc.reason}"
                )
                raise typer.Exit(code=2) from exc

            # 3. Formatear
            format_result(result, max_rows=limit, console=console)

    except FileNotFoundError as exc:
        err_console.print(f"[red]{exc}[/red]")
        raise typer.Exit(code=1) from exc


@app.command()
def schema() -> None:
    """Muestra el esquema de la BBDD conectada."""
    connection_string = _require_connection()

    adapter = get_adapter(connection_string)
    with adapter:
        schema = adapter.get_schema()

    if not schema.tables:
        console.print("[yellow]La BBDD no tiene tablas.[/yellow]")
        return

    for table in schema.tables:
        console.print(f"\n[bold cyan]{table.name}[/bold cyan]")
        for col in table.columns:
            marker = " [dim](PK)[/dim]" if col.primary_key else ""
            null_marker = "" if col.nullable else " [dim]NOT NULL[/dim]"
            console.print(
                f"  • {col.name}: [green]{col.type}[/green]{marker}{null_marker}"
            )


@app.command()
def disconnect() -> None:
    """Olvida la conexión guardada."""
    if STATE_FILE.exists():
        STATE_FILE.unlink()
        console.print("[green]Desconectado.[/green]")
    else:
        console.print("[dim]No había ninguna conexión activa.[/dim]")


@app.command()
def version() -> None:
    """Muestra la versión de dbwhisperer."""
    console.print(f"dbwhisperer v{__version__}")


def main() -> None:  # pragma: no cover
    """Entry point para python -m dbwhisperer.cli."""
    app()


if __name__ == "__main__":  # pragma: no cover
    main()
