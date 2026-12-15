"""Configuración global: variables de entorno y defaults."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

# Carga .env desde el directorio actual o padres
load_dotenv()

DEFAULT_MODEL = "claude-sonnet-4-6"
DEFAULT_LOG_LEVEL = "INFO"

# Directorio donde guardamos la conexión activa entre invocaciones
STATE_DIR = Path.home() / ".dbwhisperer"
STATE_FILE = STATE_DIR / "state.json"


@dataclass(frozen=True)
class Config:
    """Configuración leída del entorno."""

    anthropic_api_key: str | None
    model: str
    log_level: str

    @classmethod
    def load(cls) -> Config:
        return cls(
            anthropic_api_key=os.getenv("ANTHROPIC_API_KEY"),
            model=os.getenv("DBW_MODEL", DEFAULT_MODEL),
            log_level=os.getenv("DBW_LOG_LEVEL", DEFAULT_LOG_LEVEL),
        )

    def require_api_key(self) -> str:
        """Devuelve la API key o lanza un error claro si no existe."""
        if not self.anthropic_api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY no está configurada.\n"
                "Añádela a un archivo .env o exportala en tu shell:\n"
                "  export ANTHROPIC_API_KEY=sk-ant-..."
            )
        return self.anthropic_api_key
