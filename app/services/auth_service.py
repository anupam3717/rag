import bcrypt
from sqlalchemy.orm import Session

from app.db.models import AppUser
from app.db.repositories import DocumentRepository, SessionRepository, UserRepository, VisitorRepository
from app.vector_store.chroma_store import DocumentVectorStore


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def _check_password(password: str, password_hash: str) -> bool:
    return bcrypt.checkpw(password.encode(), password_hash.encode())


def signup(db_session: Session, username: str, email: str, password: str) -> AppUser:
    users = UserRepository(db_session)
    if users.get_by_username(username) is not None:
        raise ValueError(f"Username '{username}' is already taken")
    return users.create(username, email, _hash_password(password))


def login(db_session: Session, username: str, password: str) -> AppUser | None:
    user = UserRepository(db_session).get_by_username(username)
    if user is None or not _check_password(password, user.password_hash):
        return None
    return user


def migrate_anonymous_to_user(
    db_session: Session,
    vector_store: DocumentVectorStore,
    anonymous_visitor_id: int,
    user_id: int,
) -> None:
    """Moves ownership of a just-authenticated visitor's sessions, documents,
    and vector chunks from their anonymous identity to their new/existing account."""
    SessionRepository(db_session).reassign_owner(anonymous_visitor_id, user_id)
    DocumentRepository(db_session).reassign_owner(anonymous_visitor_id, user_id)
    vector_store.reassign_owner(
        from_filter={"anonymous_visitor_id": anonymous_visitor_id},
        metadata_updates={"user_id": user_id, "anonymous_visitor_id": None},
    )
    VisitorRepository(db_session).link_to_user(anonymous_visitor_id, user_id)
