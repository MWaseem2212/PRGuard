from langchain.chat_models import init_chat_model

from prguard.core.config import get_settings


def get_chat_model():
    settings = get_settings()

    if not settings.groq_api_key:
        raise ValueError("GROQ_API_KEY is not configured.")

    return init_chat_model(
        model=settings.groq_model,
        model_provider="groq",
        api_key=settings.groq_api_key.get_secret_value(),
        temperature=settings.ai_model_temperature,
        timeout=settings.ai_model_timeout,
    )
