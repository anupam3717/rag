from langchain_chroma import Chroma
from langchain_core.documents import Document as LangchainDocument
from langchain_core.embeddings import Embeddings

from app.config import CHROMA_PERSIST_DIRECTORY, RELEVANCE_SCORE_THRESHOLD, RETRIEVAL_K


class DocumentVectorStore:
    def __init__(self, embedding_model: Embeddings):
        self._chroma = Chroma(
            persist_directory=CHROMA_PERSIST_DIRECTORY, embedding_function=embedding_model
        )

    def add_chunks(self, chunks: list[LangchainDocument]) -> None:
        self._chroma.add_documents(chunks)

    def search(
        self,
        query: str,
        owner_filter: dict,
        k: int = RETRIEVAL_K,
        score_threshold: float = RELEVANCE_SCORE_THRESHOLD,
    ) -> list[LangchainDocument]:
        results = self._chroma.similarity_search_with_relevance_scores(
            query, k=k, filter=owner_filter
        )
        return [doc for doc, score in results if score >= score_threshold]

    def reassign_owner(self, from_filter: dict, metadata_updates: dict) -> None:
        matches = self._chroma._collection.get(where=from_filter, include=["metadatas"])
        ids = matches["ids"]
        if not ids:
            return
        new_metadatas = []
        for metadata in matches["metadatas"]:
            merged = {**metadata, **metadata_updates}
            new_metadatas.append(merged)
        self._chroma._collection.update(ids=ids, metadatas=new_metadatas)
