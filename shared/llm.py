"""Create chat models from the settings in shared/config.py, so switching models never needs a code change.

.env:
    ENV=development                  # or production
    MODEL=ollama                     # the provider: ollama | openai (defaults to ollama)
                                     # its model name comes from MODEL_MAPPER below

Which function builds the model, by the provider in MODEL:
    ollama      ->  _ollama: Ollama directly (OLLAMA_BASE_URL). Development only.
    openai      ->  _open_ai: OpenAI through LiteLLM, with LITELLM_BASE_URL and OPEN_AI_API_KEY from the config.
    other       ->  error. To add a provider: add it to MODEL_MAPPER, write a function like _open_ai, call it in get_llm().

Usage:
    llm = get_llm()                   # LangChain chat model, for agents and graphs
    text = call_llm("Hello!")         # just the reply text
    text = call_llm("Hello!", provider="openai", temperature=0.7)
"""
from functools import lru_cache

from langchain_core.language_models import BaseChatModel

from shared.config import settings


# provider -> the model it uses. MODEL in .env is the provider; change the model here.
MODEL_MAPPER = {
    "ollama": "llama3.2:1b",
    "openai": "gpt-5.4-mini",
}


def parse_model(provider: str) -> str:
    """The model name for a provider, straight from MODEL_MAPPER."""
    name = MODEL_MAPPER.get(provider)
    if name is None:
        raise ValueError(f"MODEL={provider!r} is not supported. Use one of: {', '.join(MODEL_MAPPER)}")
    return name


def _ollama(name: str, temperature: float) -> BaseChatModel:
    """A local Ollama model. Development only."""
    from langchain_ollama import ChatOllama

    return ChatOllama(
        model=name,
        base_url=settings.ollama_base_url,
        temperature=temperature,
        num_predict=settings.model_max_tokens,
        client_kwargs={"timeout": settings.model_timeout},
    )


def _open_ai(name: str, temperature: float) -> BaseChatModel:
    """An OpenAI model, called through LiteLLM with the base URL and key from the config."""
    if not settings.litellm_base_url:
        raise ValueError("Litellm base url not found")

    from langchain_litellm import ChatLiteLLM  # imported here: it is slow to load and not needed for Ollama

    return ChatLiteLLM(
        model=f"openai/{name}",  # LiteLLM wants '<provider>/<model>'
        api_base=settings.litellm_base_url or None,
        api_key=settings.open_ai_api_key or None,
        temperature=temperature,
        request_timeout=settings.model_timeout,
        max_tokens=settings.model_max_tokens,
        max_retries=settings.model_max_retries,
    )


@lru_cache  # create each model once, then reuse it
def get_llm(provider: str | None = "ollama", temperature: float | None = None) -> BaseChatModel:
    """Return a chat model. Anything not passed in comes from the settings."""
    provider = provider or settings.model
    name = parse_model(provider)
    if temperature is None:
        temperature = settings.model_temperature

    if provider == "ollama":
        return _ollama(name, temperature)
    if provider == "openai":
        return _open_ai(name, temperature)
    raise ValueError(f"No model builder for provider {provider!r}")


def call_llm(prompt: str | list, provider: str | None = None, temperature: float | None = None) -> str:
    """Send a prompt (or a list of messages) to the model and return the reply text."""
    messages = [{"role": "user", "content": prompt}] if isinstance(prompt, str) else prompt
    return str(get_llm(provider, temperature).invoke(messages).text)
