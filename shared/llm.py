"""Create chat models from .env, so switching models never needs a code change.

.env:
    MODEL=ollama/llama3.2:1b          # <provider>/<model-name>
    BASE_URL=http://localhost:11434   # optional
    API_KEY=                          # optional for local Ollama

Usage:
    llm = get_llm()                   # LangChain chat model, for agents and graphs
    text = call_llm("Hello!")         # just the reply text
    text = call_llm("Hello!", model="ollama/llama3.2:1b", temperature=0.7)
"""
import os
from functools import lru_cache

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

import shared.config  # noqa: F401  loads the root .env


def parse_model(model: str) -> tuple[str, str]:
    """Split 'ollama/llama3.2:1b' into ('ollama', 'llama3.2:1b')."""
    provider, _, name = model.strip().partition("/")
    if not provider or not name:
        raise ValueError(f"Model {model!r} must look like '<provider>/<model>', e.g. 'ollama/llama3.2:1b'")
    return provider.lower(), name


@lru_cache  # create each model once, then reuse it
def get_llm(model: str | None = None, temperature: float | None = None) -> BaseChatModel:
    """Return a chat model. Anything not passed in comes from .env."""
    env_model = os.getenv("MODEL")
    model = model or env_model
    if not model:
        raise ValueError("MODEL is not set. Add it to .env, e.g. MODEL=ollama/llama3.2:1b")
    provider, name = parse_model(model)

    if temperature is None:
        temperature = float(os.getenv("MODEL_TEMPERATURE", "0"))

    # BASE_URL and API_KEY belong to the provider in MODEL. For another provider,
    # its LangChain package reads its own env var instead (e.g. GOOGLE_API_KEY).
    base_url, api_key = None, None
    if env_model and parse_model(env_model)[0] == provider:
        base_url = os.getenv("BASE_URL") or None
        api_key = os.getenv("API_KEY") or None
    timeout = float(os.getenv("MODEL_TIMEOUT", "60"))
    max_tokens = int(os.getenv("MODEL_MAX_TOKENS", "1024"))  # caps reply length, so a model can't run forever

    if provider == "ollama":
        # Ollama takes its timeout and API key through its HTTP client settings.
        headers = {"Authorization": f"Bearer {api_key}"} if api_key else None
        options = {"client_kwargs": {"timeout": timeout, "headers": headers}, "num_predict": max_tokens}
    else:
        options = {"timeout": timeout, "max_retries": int(os.getenv("MODEL_MAX_RETRIES", "2")), "max_tokens": max_tokens}
        if api_key:
            options["api_key"] = api_key

    if base_url:
        options["base_url"] = base_url

    return init_chat_model(name, model_provider=provider, temperature=temperature, **options)


def call_llm(prompt: str | list, model: str | None = None, temperature: float | None = None) -> str:
    """Send a prompt (or a list of messages) to the model and return the reply text."""
    messages = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
    return str(get_llm(model, temperature).invoke(messages).text)

