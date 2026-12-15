"""Detección y bloqueo de SQL potencialmente destructivo.

Este módulo es la última línea de defensa. Aunque el prompt del LLM
insiste en solo generar SELECT, no confiamos en la buena voluntad del
modelo — validamos siempre el SQL antes de ejecutarlo.
"""

from __future__ import annotations

import re

import sqlparse

# Palabras clave que nunca deben aparecer como comando principal ni en subquery
DESTRUCTIVE_KEYWORDS = frozenset({
    "DROP",
    "DELETE",
    "UPDATE",
    "INSERT",
    "ALTER",
    "TRUNCATE",
    "CREATE",
    "GRANT",
    "REVOKE",
    "REPLACE",
    "MERGE",
    "ATTACH",
    "DETACH",
})

# Solo estos verbos son válidos como primera palabra de la sentencia
ALLOWED_LEADING = frozenset({"SELECT", "WITH"})


class UnsafeQueryError(Exception):
    """Lanzada cuando el SQL contiene operaciones no permitidas."""

    def __init__(self, sql: str, reason: str) -> None:
        self.sql = sql
        self.reason = reason
        super().__init__(f"Query rechazada: {reason}\n\nSQL:\n{sql}")


def is_safe(sql: str) -> bool:
    """Devuelve True si el SQL es una lectura pura (SELECT o WITH … SELECT)."""
    try:
        _check(sql)
    except UnsafeQueryError:
        return False
    return True


def enforce_safety(sql: str) -> None:
    """Valida el SQL. Lanza `UnsafeQueryError` si no es seguro."""
    _check(sql)


def _check(sql: str) -> None:
    if not sql or not sql.strip():
        raise UnsafeQueryError(sql, "SQL vacío")

    parsed = sqlparse.parse(sql)
    if not parsed:
        raise UnsafeQueryError(sql, "No se pudo parsear el SQL")

    # Solo permitimos una sentencia — evita "SELECT 1; DROP TABLE users"
    non_empty = [
        s for s in parsed if s.tokens and any(not t.is_whitespace for t in s.tokens)
    ]
    if len(non_empty) > 1:
        raise UnsafeQueryError(
            sql, "Se detectaron múltiples sentencias; solo se permite una"
        )

    statement = non_empty[0]

    # Verbo principal
    first_token = statement.token_first(skip_ws=True, skip_cm=True)
    if first_token is None:
        raise UnsafeQueryError(sql, "SQL sin token inicial")

    leading = first_token.value.upper()
    if leading not in ALLOWED_LEADING:
        raise UnsafeQueryError(
            sql, f"El SQL debe empezar por SELECT o WITH, no por {leading}"
        )

    # Búsqueda paranoica de keywords destructivas en cualquier lugar del SQL,
    # respetando word boundaries y saltándonos strings literales
    normalized = _strip_string_literals(sql).upper()
    for keyword in DESTRUCTIVE_KEYWORDS:
        if re.search(rf"\b{keyword}\b", normalized):
            raise UnsafeQueryError(
                sql, f"Palabra clave prohibida detectada: {keyword}"
            )


def _strip_string_literals(sql: str) -> str:
    """Sustituye contenido de strings por espacios para no dar falsos positivos.

    Ejemplo: SELECT 'DROP TABLE' AS msg  ->  SELECT '          ' AS msg
    """
    # Strings con comillas simples (SQL estándar). No manejamos comentarios.
    return re.sub(r"'[^']*'", lambda m: "'" + " " * (len(m.group(0)) - 2) + "'", sql)
