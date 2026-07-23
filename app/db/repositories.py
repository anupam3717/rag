import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import (
    AnonymousVisitor,
    AppUser,
    ChatMessage,
    ChatSession,
    ConversationSummary,
    Document,
)
from app.owner import OwnerRef


class UserRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_username(self, username: str) -> AppUser | None:
        return self.session.scalar(select(AppUser).where(AppUser.username == username))

    def create(self, username: str, email: str, password_hash: str) -> AppUser:
        user = AppUser(username=username, email=email, password_hash=password_hash)
        self.session.add(user)
        self.session.flush()
        return user


class VisitorRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_or_create_by_uuid(
        self, anonymous_uuid: str, ip_hash: str | None, user_agent: str | None
    ) -> AnonymousVisitor:
        visitor = self.session.scalar(
            select(AnonymousVisitor).where(AnonymousVisitor.anonymous_uuid == anonymous_uuid)
        )
        if visitor is None:
            visitor = AnonymousVisitor(
                anonymous_uuid=anonymous_uuid, ip_hash=ip_hash, user_agent=user_agent
            )
            self.session.add(visitor)
            self.session.flush()
        else:
            visitor.last_seen_at = datetime.datetime.utcnow()
        return visitor

    def link_to_user(self, visitor_id: int, user_id: int) -> None:
        visitor = self.session.get(AnonymousVisitor, visitor_id)
        visitor.linked_user_id = user_id


class SessionRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_or_create_active_session(self, owner: OwnerRef) -> ChatSession:
        stmt = select(ChatSession).where(
            *(
                [ChatSession.user_id == owner.id]
                if owner.is_user
                else [ChatSession.anonymous_visitor_id == owner.id]
            )
        ).order_by(ChatSession.updated_at.desc())
        chat_session = self.session.scalar(stmt)
        if chat_session is None:
            chat_session = ChatSession(
                user_id=owner.id if owner.is_user else None,
                anonymous_visitor_id=None if owner.is_user else owner.id,
            )
            self.session.add(chat_session)
            self.session.flush()
        return chat_session

    def reassign_owner(self, anonymous_visitor_id: int, user_id: int) -> None:
        stmt = select(ChatSession).where(ChatSession.anonymous_visitor_id == anonymous_visitor_id)
        for chat_session in self.session.scalars(stmt):
            chat_session.user_id = user_id
            chat_session.anonymous_visitor_id = None


class MessageRepository:
    def __init__(self, session: Session):
        self.session = session

    def add_message(self, session_id: int, role: str, content: str) -> ChatMessage:
        message = ChatMessage(session_id=session_id, role=role, content=content)
        self.session.add(message)
        self.session.flush()
        return message

    def get_recent(self, session_id: int, limit: int) -> list[ChatMessage]:
        stmt = (
            select(ChatMessage)
            .where(ChatMessage.session_id == session_id)
            .order_by(ChatMessage.id.desc())
            .limit(limit)
        )
        return list(reversed(self.session.scalars(stmt).all()))

    def count(self, session_id: int) -> int:
        stmt = select(ChatMessage).where(ChatMessage.session_id == session_id)
        return len(self.session.scalars(stmt).all())

    def get_older_unsummarized(
        self, session_id: int, summarized_through_message_id: int | None
    ) -> list[ChatMessage]:
        stmt = select(ChatMessage).where(ChatMessage.session_id == session_id)
        if summarized_through_message_id is not None:
            stmt = stmt.where(ChatMessage.id > summarized_through_message_id)
        return list(self.session.scalars(stmt.order_by(ChatMessage.id)).all())


class SummaryRepository:
    def __init__(self, session: Session):
        self.session = session

    def get_by_session(self, session_id: int) -> ConversationSummary | None:
        return self.session.get(ConversationSummary, session_id)

    def upsert(self, session_id: int, summary: str, summarized_through_message_id: int) -> None:
        row = self.get_by_session(session_id)
        if row is None:
            row = ConversationSummary(
                session_id=session_id,
                summary=summary,
                summarized_through_message_id=summarized_through_message_id,
            )
            self.session.add(row)
        else:
            row.summary = summary
            row.summarized_through_message_id = summarized_through_message_id


class DocumentRepository:
    def __init__(self, session: Session):
        self.session = session

    def create(self, owner: OwnerRef, file_name: str, storage_path: str) -> Document:
        document = Document(
            user_id=owner.id if owner.is_user else None,
            anonymous_visitor_id=None if owner.is_user else owner.id,
            file_name=file_name,
            storage_path=storage_path,
            status="processing",
        )
        self.session.add(document)
        self.session.flush()
        return document

    def update_status(self, document_id: int, status: str) -> None:
        document = self.session.get(Document, document_id)
        document.status = status

    def reassign_owner(self, anonymous_visitor_id: int, user_id: int) -> None:
        stmt = select(Document).where(Document.anonymous_visitor_id == anonymous_visitor_id)
        for document in self.session.scalars(stmt):
            document.user_id = user_id
            document.anonymous_visitor_id = None
