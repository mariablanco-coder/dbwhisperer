"""Lógica principal de dbwhisperer: traducir, ejecutar, formatear."""

from dbwhisperer.core.executor import ExecutionResult, execute_query
from dbwhisperer.core.formatter import format_result
from dbwhisperer.core.translator import translate_question

__all__ = [
    "ExecutionResult",
    "execute_query",
    "format_result",
    "translate_question",
]
