"""Traducción de pregunta en lenguaje natural a SQL."""

from __future__ import annotations

from dbwhisperer.adapters.base import DBAdapter
from dbwhisperer.llm import LLMClient


def translate_question(
    adapter: DBAdapter,
    question: str,
    llm: LLMClient | None = None,
) -> str:
    """Traduce una pregunta a SQL usando el LLM y el esquema real de la BBDD.

    Args:
        adapter: adapter ya conectado a la BBDD.
        question: pregunta del usuario en lenguaje natural.
        llm: cliente LLM (opcional, se crea uno por defecto).

    Returns:
        SQL como string, sin markdown ni prosa.
    """
    llm = llm or LLMClient()
    schema = adapter.get_schema()
    sql = llm.translate(
        dialect=adapter.dialect(),
        schema_ddl=schema.to_ddl(),
        question=question,
    )
    return sql
