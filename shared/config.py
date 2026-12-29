"""All settings, in one place. Read once from the root .env and the environment.

    from shared.config import settings
    settings.model, settings.is_production, ...

Nothing else in the code calls os.getenv. To add a setting: add a field and a line below,
then document it in .env.example. Values already in the environment (e.g. from
docker-compose.yml) win over .env.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

REPO_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(REPO_ROOT / ".env")


def _text(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


@dataclass(frozen=True)
class Settings:
    # Where the app runs: "development" (default) or "production"
    environment: str

    # LLM
    model: str                # the provider: ollama | openai (its model is in shared/llm.py MODEL_MAPPER)
    model_temperature: float
    model_timeout: float      # seconds
    model_max_tokens: int
    model_max_retries: int
    ollama_base_url: str      # Ollama server (development)
    litellm_base_url: str     # LiteLLM endpoint (required in production)
    open_ai_api_key: str      # OpenAI key, sent to the LiteLLM endpoint

    # Vector database
    chroma_url: str

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


settings = Settings(
    environment=_text("ENV", "development").lower(),
    model=_text("MODEL") or "ollama",  # default: local Ollama, with the model from MODEL_MAPPER in shared/llm.py
    model_temperature=float(_text("MODEL_TEMPERATURE", "0")),
    model_timeout=float(_text("MODEL_TIMEOUT", "60")),
    model_max_tokens=int(_text("MODEL_MAX_TOKENS", "1024")),  # caps reply length, so a model can't run forever
    model_max_retries=int(_text("MODEL_MAX_RETRIES", "2")),
    ollama_base_url=_text("OLLAMA_BASE_URL", "http://localhost:11434"),
    litellm_base_url=_text("LITELLM_BASE_URL"),
    open_ai_api_key=_text("OPEN_AI_API_KEY"),
    chroma_url=_text("CHROMA_URL"),
)
