from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel

from app.config import MODEL_PROVIDER


def get_chat_model() -> BaseChatModel:
    if MODEL_PROVIDER == "openai":
        from app.llm.providers.openai_provider import build_chat_model

        return build_chat_model()
    raise ValueError(f"Unknown MODEL_PROVIDER: {MODEL_PROVIDER}")


def get_embedding_model() -> Embeddings:
    if MODEL_PROVIDER == "openai":
        from app.llm.providers.openai_provider import build_embedding_model

        return build_embedding_model()
    raise ValueError(f"Unknown MODEL_PROVIDER: {MODEL_PROVIDER}")
