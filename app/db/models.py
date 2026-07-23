import datetime

from sqlalchemy import CheckConstraint, DateTime, Enum, ForeignKey, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class AppUser(Base):
    __tablename__ = "app_users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(unique=True)
    email: Mapped[str] = mapped_column(unique=True)
    password_hash: Mapped[str]
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())


class AnonymousVisitor(Base):
    __tablename__ = "anonymous_visitors"

    id: Mapped[int] = mapped_column(primary_key=True)
    anonymous_uuid: Mapped[str] = mapped_column(unique=True)
    first_seen_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    last_seen_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )
    ip_hash: Mapped[str | None]
    user_agent: Mapped[str | None]
    linked_user_id: Mapped[int | None] = mapped_column(ForeignKey("app_users.id"))


class ChatSession(Base):
    __tablename__ = "chat_sessions"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND anonymous_visitor_id IS NULL) OR "
            "(user_id IS NULL AND anonymous_visitor_id IS NOT NULL)",
            name="chk_chat_sessions_single_owner",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("app_users.id"))
    anonymous_visitor_id: Mapped[int | None] = mapped_column(ForeignKey("anonymous_visitors.id"))
    title: Mapped[str | None]
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    messages: Mapped[list["ChatMessage"]] = relationship(back_populates="session")


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[int] = mapped_column(primary_key=True)
    session_id: Mapped[int] = mapped_column(ForeignKey("chat_sessions.id"))
    role: Mapped[str] = mapped_column(Enum("user", "assistant", "system"))
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())

    session: Mapped["ChatSession"] = relationship(back_populates="messages")


class ConversationSummary(Base):
    __tablename__ = "conversation_summaries"

    session_id: Mapped[int] = mapped_column(ForeignKey("chat_sessions.id"), primary_key=True)
    summary: Mapped[str] = mapped_column(Text)
    summarized_through_message_id: Mapped[int] = mapped_column(ForeignKey("chat_messages.id"))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )


class Document(Base):
    __tablename__ = "documents"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int | None] = mapped_column(ForeignKey("app_users.id"))
    anonymous_visitor_id: Mapped[int | None] = mapped_column(ForeignKey("anonymous_visitors.id"))
    file_name: Mapped[str]
    storage_path: Mapped[str]
    status: Mapped[str] = mapped_column(
        Enum("uploaded", "processing", "ready", "failed"), default="uploaded"
    )
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, server_default=func.now())
