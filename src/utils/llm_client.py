from langchain_groq import ChatGroq
from langchain_openai import ChatOpenAI
from src.utils.config import (
    PROVIDER_GROQ,
    PROVIDER_OPENAI,
    DEFAULT_GROQ_MODEL,
    DEFAULT_OPENAI_MODEL,
    GROQ_API_KEY,
    OPENAI_API_KEY,
)


class LLMFactory:
    def get_llm_model(self, provider: str, llm_name: str = None):
        """
        Return a LangChain LLM instance based on provider.

        To add a new provider: add a _get_<name>_model() method and one
        branch in this method. No other files need to change.
        """
        try:
            if provider.lower() == PROVIDER_GROQ:
                return self._get_groq_model(llm_name)
            elif provider.lower() == PROVIDER_OPENAI:
                return self._get_openai_model(llm_name)
            else:
                raise ValueError(
                    f"Unsupported provider: '{provider}'. "
                    f"Supported: {PROVIDER_GROQ}, {PROVIDER_OPENAI}"
                )
        except Exception as e:
            raise ValueError(f"Error initializing {provider} LLM: {e}") from e

    def _get_groq_model(self, llm_name: str = None) -> ChatGroq:
        if not GROQ_API_KEY:
            raise ValueError(
                "GROQ_API_KEY is missing. Set it in your .env file."
            )
        return ChatGroq(
            api_key=GROQ_API_KEY,
            model=llm_name or DEFAULT_GROQ_MODEL,
            temperature=0.3,
        )

    def _get_openai_model(self, llm_name: str = None) -> ChatOpenAI:
        if not OPENAI_API_KEY:
            raise ValueError(
                "OPENAI_API_KEY is missing. Set it in your .env file."
            )
        return ChatOpenAI(
            api_key=OPENAI_API_KEY,
            model=llm_name or DEFAULT_OPENAI_MODEL,
            temperature=0.3,
        )
