"""Cliente delgado alrededor del SDK de Anthropic."""

from __future__ import annotations

import anthropic

from dbwhisperer.config import Config
from dbwhisperer.llm.prompts import SYSTEM_PROMPT, build_messages


class LLMClient:
    """Wrapper de la API de Anthropic para traducir NL a SQL."""

    def __init__(self, config: Config | None = None) -> None:
        self.config = config or Config.load()
        api_key = self.config.require_api_key()
        self._client = anthropic.Anthropic(api_key=api_key)

    def translate(
        self,
        *,
        dialect: str,
        schema_ddl: str,
        question: str,
        max_tokens: int = 1024,
    ) -> str:
        """Traduce una pregunta en lenguaje natural a SQL.

        Devuelve el SQL como string plano, sin cercos ni prosa.
        """
        response = self._client.messages.create(
            model=self.config.model,
            max_tokens=max_tokens,
            system=SYSTEM_PROMPT,
            messages=build_messages(
                dialect=dialect,
                schema_ddl=schema_ddl,
                question=question,
            ),
        )

        # El modelo puede devolver bloques de contenido; concatenamos texto
        parts = []
        for block in response.content:
            if getattr(block, "type", None) == "text":
                parts.append(block.text)
        raw = "".join(parts).strip()

        return _clean_sql(raw)


def _clean_sql(raw: str) -> str:
    """Limpia posibles envolturas markdown que a veces el LLM añade a pesar del prompt."""
    text = raw.strip()

    # Quitar cercos de código si aparecen
    if text.startswith("```"):
        # Quitar primera línea del cerco
        lines = text.split("\n")
        # Primera línea suele ser ```sql o ```
        lines = lines[1:]
        # Última línea suele ser ```
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()

    return text
