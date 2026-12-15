"""One place to create chat models, so every agent uses the same defaults."""
import os

from langchain_google_genai import ChatGoogleGenerativeAI

import shared.config  # noqa: F401  loads the root .env

DEFAULT_MODEL = "gemini-2.5-flash"


def get_llm(model: str | None = None, temperature: float = 0.0, **kwargs) -> ChatGoogleGenerativeAI:
    """Return a Gemini chat model. Override the default with GEMINI_MODEL in .env."""
    return ChatGoogleGenerativeAI(
        model=model or os.getenv("GEMINI_MODEL", DEFAULT_MODEL),
        temperature=temperature,
        **kwargs,
    )
