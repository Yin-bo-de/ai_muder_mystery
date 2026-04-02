from backend.config.settings import settings
from backend.core.llm.base import BaseLLM

def get_llm() -> BaseLLM:
    """获取LLM实例"""
    if settings.llm_provider == "openai":
        from backend.core.llm.providers.openai import OpenAILLM
        return OpenAILLM()
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")

llm = get_llm()

__all__ = ["llm", "BaseLLM", "get_llm"]
