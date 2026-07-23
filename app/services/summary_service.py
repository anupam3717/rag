from langchain_core.language_models import BaseChatModel
from sqlalchemy.orm import Session

from app.config import RECENT_MESSAGES_COUNT, SUMMARY_MESSAGE_THRESHOLD
from app.db.repositories import MessageRepository, SummaryRepository

_SUMMARY_PROMPT = (
    "Summarize the following conversation excerpt concisely and factually, "
    "preserving names, decisions, and facts a future turn might need. "
    "If a prior summary is given, merge it with the new messages into one updated summary.\n\n"
)


def maybe_summarize(db_session: Session, chat_model: BaseChatModel, session_id: int) -> None:
    messages = MessageRepository(db_session)
    summaries = SummaryRepository(db_session)

    if messages.count(session_id) < SUMMARY_MESSAGE_THRESHOLD:
        return

    existing = summaries.get_by_session(session_id)
    last_summarized_id = existing.summarized_through_message_id if existing else None

    older_unsummarized = messages.get_older_unsummarized(session_id, last_summarized_id)
    to_summarize = older_unsummarized[:-RECENT_MESSAGES_COUNT] if older_unsummarized else []
    if not to_summarize:
        return

    transcript = "\n".join(f"{m.role}: {m.content}" for m in to_summarize)
    prompt = _SUMMARY_PROMPT
    if existing:
        prompt += f"Prior summary:\n{existing.summary}\n\n"
    prompt += f"New messages:\n{transcript}"

    new_summary = chat_model.invoke(prompt).content
    summaries.upsert(session_id, new_summary, to_summarize[-1].id)
