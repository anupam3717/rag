from langchain_core.language_models import BaseChatModel
from sqlalchemy.orm import Session

from app.db.repositories import MessageRepository, SessionRepository, SummaryRepository
from app.owner import OwnerRef
from app.services.summary_service import maybe_summarize
from app.vector_store.chroma_store import DocumentVectorStore

_SYSTEM_PROMPT = (
    "You are a helpful assistant. If document context is provided, ground your "
    "answer in it and say when the context doesn't cover the question."
)


def handle_question(
    db_session: Session,
    chat_model: BaseChatModel,
    vector_store: DocumentVectorStore,
    owner: OwnerRef,
    question: str,
) -> str:
    sessions = SessionRepository(db_session)
    messages = MessageRepository(db_session)
    summaries = SummaryRepository(db_session)

    chat_session = sessions.get_or_create_active_session(owner)
    messages.add_message(chat_session.id, "user", question)

    summary = summaries.get_by_session(chat_session.id)
    recent = messages.get_recent(chat_session.id, limit=15)

    chunks = vector_store.search(question, owner_filter=owner.as_column_filter())

    llm_messages = [("system", _SYSTEM_PROMPT)]
    if summary:
        llm_messages.append(("system", f"Conversation summary so far:\n{summary.summary}"))
    if chunks:
        context = "\n\n".join(chunk.page_content for chunk in chunks)
        llm_messages.append(("system", f"Relevant document context:\n{context}"))
    llm_messages.extend((m.role, m.content) for m in recent)

    answer = chat_model.invoke(llm_messages).content
    messages.add_message(chat_session.id, "assistant", answer)

    maybe_summarize(db_session, chat_model, chat_session.id)

    return answer
