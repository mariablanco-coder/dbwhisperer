# dbwhisperer

*[Versión en español](README.es.md)*

**Talk to your SQL database in natural language.** Powered by Claude.

```
$ dbw connect sqlite:///examples/demo.db
✓ Conectado. Dialecto: sqlite. 6 tablas detectadas.

$ dbw ask "top 5 productos más vendidos"

SELECT p.nombre, SUM(lv.cantidad) AS unidades
FROM productos p
JOIN lineas_venta lv ON p.id = lv.producto_id
GROUP BY p.id
ORDER BY unidades DESC
LIMIT 5;

┌───────────────────────────────────┬──────────┐
│ nombre                            │ unidades │
├───────────────────────────────────┼──────────┤
│ Muñequera Bullpadel               │ 52       │
│ Adidas Omega 7 2025               │ 52       │
│ Pantalón corto Nox Rojo           │ 51       │
│ Zapatilla Siux Court Pro talla 38 │ 50       │
│ Paletero Wilson Master            │ 48       │
└───────────────────────────────────┴──────────┘
5 filas.
```

> The demo database is a fictional padel shop with data in Spanish, so the example questions are in Spanish too. Questions in English work just as well.

---

## What is it?

A command-line tool that turns plain-language questions into SQL. Connect it to your database, ask a question, and you get:

1. The **generated SQL**, so you can check it before it runs.
2. The **result as a readable table** in your terminal.

It is designed to be **safe by default** (read-only queries only), **transparent** (it always shows the SQL first) and **extensible** to different database engines.

It started as a way to query a large legacy ERP database (Firebird, 700+ tables) without having to memorise its schema.

## Features

- 🧠 **Natural language → SQL** with Claude (Anthropic API).
- 🔒 **Safety guardrails**: blocks `DROP`, `DELETE`, `UPDATE`, `INSERT`, `ALTER`, `TRUNCATE`, multiple statements and any other write operation, even if the LLM generates them.
- 👀 **Transparency**: the SQL is always shown before it runs.
- 🎯 **`--dry-run`**: get the SQL without running it.
- 🗣️ **Dialect-aware prompts**: specific rules for SQLite, Firebird and PostgreSQL syntax.
- 📊 **Clean terminal output** with [rich](https://github.com/Textualize/rich).
- 🔌 **Pluggable adapters**: one class per database engine.

## Installation

```bash
git clone https://github.com/mariablanco-coder/dbwhisperer
cd dbwhisperer
pip install -e .

# With Firebird support (uses firebirdsql: pure Python, no DLLs needed)
pip install -e '.[firebird]'
```

You need an **Anthropic API key** from the [Anthropic Console](https://console.anthropic.com/):

```bash
cp .env.example .env
# Edit .env and set ANTHROPIC_API_KEY
```

## Usage

```bash
# 1. Connect to a database
dbw connect sqlite:///examples/demo.db

# 2. Ask anything
dbw ask "how many products are out of stock?"
dbw ask "top 5 customers by revenue in 2026"
dbw ask "which brand sells the most rackets?"

# 3. Only show the SQL, don't run it
dbw ask "sales by month" --dry-run

# 4. Run without asking for confirmation
dbw ask "products with no stock" --yes

# Show the schema of the connected database
dbw schema

# Forget the saved connection
dbw disconnect
```

## Try it without your own database

`examples/demo.db` is included: a fictional padel shop with 75 products, 100 customers and 500 sales. To regenerate it:

```bash
python examples/seed.py
```

## Supported databases

| Engine     | Status   | Connection string                               |
|------------|----------|-------------------------------------------------|
| SQLite     | ✅ MVP   | `sqlite:///path/to/db.sqlite`                   |
| Firebird   | 🧪 Beta  | `firebird://user:password@host:port/path/to/db.fdb` |
| PostgreSQL | 🔜 v0.2  | planned                                          |
| MySQL      | 🔜 v0.3  | planned                                          |

Adding an engine means implementing the `DBAdapter` interface (around 80 lines). See `dbwhisperer/adapters/sqlite.py` as a reference.

## Architecture

```
┌─────────────┐   question    ┌──────────────┐   SQL   ┌─────────────┐
│    User     │──────────────>│  Translator  │────────>│  Guardrails │
└─────────────┘               └──────┬───────┘         └──────┬──────┘
                                     │                        │
                                     ▼                        ▼
                              ┌──────────────┐         ┌─────────────┐
                              │  LLM Client  │         │   Executor  │
                              │  (Anthropic) │         └──────┬──────┘
                              └──────────────┘                │
                                                              ▼
                                                       ┌─────────────┐
                                                       │   Adapter   │
                                                       │  (SQLite,   │
                                                       │  Firebird…) │
                                                       └─────────────┘
```

- `adapters/`: database engine abstraction. Each engine implements `DBAdapter`.
- `llm/`: Anthropic client. Prompts are versioned and kept separate from the code.
- `core/`: orchestration (translator, executor, formatter).
- `safety/`: guardrails that validate the SQL before it runs.

## Security

`dbwhisperer` is built for **reading** data, not changing it. Guardrails only allow `SELECT` or `WITH … SELECT` and reject everything else.

Even so, in production **use a database user with read-only permissions**. Don't rely only on application-level checks.

## Roadmap

- [ ] `v0.2`: PostgreSQL support
- [ ] `v0.2`: Conversational mode (context between questions)
- [ ] `v0.2`: Export results to CSV/Excel
- [ ] `v0.2`: Evaluation set of question → expected-result pairs to measure accuracy
- [ ] `v0.3`: MySQL support
- [ ] `v1.0`: Publish on PyPI

## Development

```bash
pip install -e '.[dev]'
pytest
ruff check .
```

## License

All rights reserved. Contact me if you'd like to use it.

## Author

Built by María Udrea as a personal project to go deeper into applied LLMs and CLI tool design.
