# dbwhisperer

*[English version](README.md)*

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

---

## ¿Qué es esto?

Una herramienta CLI que traduce preguntas en lenguaje natural a SQL. Le conectas
tu base de datos, le haces una pregunta, y te devuelve:

1. El **SQL generado**, para que lo veas antes de ejecutarlo.
2. El **resultado en una tabla** legible en el terminal.

Diseñada para ser **segura por defecto** (solo permite SELECT), **transparente**
(siempre muestra el SQL antes de ejecutarlo) y **extensible** a múltiples motores
de BBDD.

## Features

- 🧠 **Natural language → SQL** usando Claude (Anthropic).
- 🔒 **Guardrails de seguridad**: bloquea DROP, DELETE, UPDATE, INSERT, ALTER,
  TRUNCATE y cualquier operación destructiva.
- 👀 **Transparencia**: siempre muestra el SQL generado antes de ejecutarlo.
- 🎯 **`--dry-run`**: obtén el SQL sin ejecutarlo (útil para revisar o copiar
  a otras herramientas).
- 📊 **Salida bonita** con [rich](https://github.com/Textualize/rich).
- 🔌 **Arquitectura extensible**: adapters intercambiables por motor de BBDD.

## Instalación

```bash
# Desde el repo (modo desarrollo)
git clone https://github.com/mariablanco-coder/dbwhisperer
cd dbwhisperer
pip install -e .

# Con soporte Firebird
pip install -e '.[firebird]'   # usa firebirdsql (Python puro, sin DLLs)
```

Necesitas una **API key de Anthropic**. Cópiala del [console](https://console.anthropic.com/)
y ponla en un archivo `.env`:

```bash
cp .env.example .env
# Edita .env y pon tu ANTHROPIC_API_KEY
```

## Uso

```bash
# 1. Conecta a la BBDD
dbw connect sqlite:///examples/demo.db

# 2. Pregunta lo que quieras
dbw ask "cuántos productos hay en stock?"
dbw ask "top 5 clientes por ingresos en 2026"
dbw ask "qué marca vende más palas?"

# 3. Solo ver el SQL, sin ejecutar
dbw ask "ventas por mes" --dry-run

# 4. Ejecutar sin confirmación
dbw ask "productos sin stock" --yes

# Ver el esquema de la BBDD conectada
dbw schema

# Cerrar la conexión guardada
dbw disconnect
```

## Motores soportados

| Motor      | Estado    | Connection string                                    |
|------------|-----------|------------------------------------------------------|
| SQLite     | ✅ MVP    | `sqlite:///path/to/db.sqlite`                       |
| Firebird   | 🧪 Beta   | `firebird://user:pw@host:port/path/to/db.fdb`       |
| PostgreSQL | 🔜 v0.2   | (planeado)                                          |
| MySQL      | 🔜 v0.3   | (planeado)                                          |

Añadir un motor nuevo es implementar la interfaz `DBAdapter`
(unas 80 líneas de código). Ver `dbwhisperer/adapters/sqlite.py` como referencia.

## Prueba rápida sin BBDD propia

```bash
# Genera la BBDD demo (tienda de pádel ficticia)
python examples/seed.py

# Conecta y prueba
dbw connect sqlite:///examples/demo.db
dbw ask "ingresos totales por categoría de producto"
```

## Arquitectura

```
┌─────────────┐   pregunta    ┌──────────────┐   SQL   ┌─────────────┐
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

**Piezas principales:**

- `adapters/` — abstracción de motores de BBDD. Cada motor implementa la
  interfaz `DBAdapter`.
- `llm/` — cliente e interacción con Anthropic. Prompts versionados y separados
  del código.
- `core/` — orquestación: translator, executor, formatter.
- `safety/` — guardrails que validan el SQL antes de ejecutarlo.

## Seguridad

`dbwhisperer` está diseñada para consulta de datos, **no** para modificarlos.
Los guardrails bloquean por defecto cualquier operación que no sea `SELECT` o
`WITH … SELECT`, incluso si el LLM las genera:

- ❌ `DROP`, `DELETE`, `UPDATE`, `INSERT`
- ❌ `ALTER`, `TRUNCATE`, `CREATE`
- ❌ `GRANT`, `REVOKE`, `MERGE`, `ATTACH`, `DETACH`
- ❌ Múltiples sentencias en una misma consulta (`SELECT 1; DROP TABLE …`)

Aun así, para producción se recomienda **usar un usuario de BBDD con permisos
de solo lectura** — no confíes solo en la validación a nivel aplicación.

## Roadmap

- [ ] `v0.2` — Soporte PostgreSQL.
- [ ] `v0.2` — Modo conversacional (memoria de contexto entre preguntas).
- [ ] `v0.2` — Exportar resultados a CSV/Excel.
- [ ] `v0.3` — Soporte MySQL.
- [ ] `v0.3` — Historial de queries y explicación en NL del resultado.
- [ ] `v1.0` — Publicación en PyPI.

## Desarrollo

```bash
# Instalar deps de desarrollo
pip install -e '.[dev]'

# Tests
pytest

# Linter
ruff check .
ruff format .
```

## Licencia

Todos los derechos reservados. Escríbeme si quieres usarlo.

## Autora

Hecho por [María Udrea](https://www.linkedin.com/in/maria-akita-udrea) como proyecto
personal para profundizar en LLMs aplicados y arquitectura de herramientas CLI.
