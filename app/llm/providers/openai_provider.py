from langchain_core.embeddings import Embeddings
from langchain_core.language_models import BaseChatModel
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.config import CHAT_MODEL_NAME


def build_chat_model() -> BaseChatModel:
    return ChatOpenAI(model=CHAT_MODEL_NAME)


def build_embedding_model() -> Embeddings:
    return OpenAIEmbeddings()
