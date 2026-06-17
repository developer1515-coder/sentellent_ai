"""
LLM factory — returns a LangChain chat model configured for the active provider.

Set LLM_PROVIDER=openai  (default) → ChatOpenAI
Set LLM_PROVIDER=gemini           → ChatGoogleGenerativeAI

The Gemini path uses the native langchain-google-genai integration which
correctly preserves thought_signatures in function-call message roundtrips.
Thinking is disabled (thinking_budget=0) so tool calls work without requiring
thought_signatures in follow-up ToolMessage → functionResponse payloads.
"""
from functools import lru_cache
from langchain_core.language_models.chat_models import BaseChatModel


def get_chat_llm(
    *,
    streaming: bool = True,
    temperature: float = 0.2,
) -> BaseChatModel:
    """Return the configured chat LLM (OpenAI or Gemini)."""
    from app.config import settings

    if settings.LLM_PROVIDER.lower() == "gemini":
        return _build_gemini_llm(streaming=streaming, temperature=temperature)
    return _build_openai_llm(streaming=streaming, temperature=temperature)


def _build_openai_llm(*, streaming: bool, temperature: float) -> BaseChatModel:
    from langchain_openai import ChatOpenAI
    from app.config import settings

    kwargs: dict = dict(
        model=settings.OPENAI_MODEL,
        api_key=settings.OPENAI_API_KEY,
        streaming=streaming,
        temperature=temperature,
    )
    if settings.OPENAI_BASE_URL:
        kwargs["base_url"] = settings.OPENAI_BASE_URL

    return ChatOpenAI(**kwargs)


def _build_gemini_llm(*, streaming: bool, temperature: float) -> BaseChatModel:
    """
    Build a Gemini LLM via langchain-google-genai.

    Thinking is disabled so that tool calls work correctly:
      - Gemini thinking models embed a `thought_signature` in `functionCall` parts.
      - When LangChain reconstructs message history it cannot preserve that field.
      - Gemini then rejects the follow-up with 400 "missing thought_signature".
      - Setting thinking_budget=0 prevents thinking from being added at all,
        which avoids the signature mismatch entirely.
    """
    from langchain_google_genai import ChatGoogleGenerativeAI
    from app.config import settings

    model = settings.GEMINI_MODEL

    # thinking_config is only supported on models that have a thinking variant
    # (gemini-2.5-*, gemini-2.0-flash-thinking). For gemini-1.5-* or
    # gemini-2.0-flash (non-thinking), omit it entirely.
    _thinking_capable = ("2.5" in model or "thinking" in model)

    generation_config: dict = {}
    if _thinking_capable:
        generation_config["thinking_config"] = {"thinking_budget": 0}

    kwargs = {
        "model": model,
        "google_api_key": settings.GEMINI_API_KEY,
        "streaming": streaming,
        "temperature": temperature,
    }
    
    if generation_config:
        kwargs["model_kwargs"] = {"generation_config": generation_config}

    return ChatGoogleGenerativeAI(**kwargs)
