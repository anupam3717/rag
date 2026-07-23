import uuid

import streamlit as st
from sqlalchemy.orm import Session

from app.config import hash_ip
from app.db.repositories import VisitorRepository
from app.owner import OwnerRef


def resolve_owner(db_session: Session) -> OwnerRef:
    """Logged-in user takes priority; otherwise resolves/creates the
    session-scoped anonymous visitor (see plan: no cross-visit cookie
    persistence, resets on page reload)."""
    app_user = st.session_state.get("app_user")
    if app_user is not None:
        return OwnerRef(kind="user", id=app_user["id"])

    if "anonymous_uuid" not in st.session_state:
        st.session_state["anonymous_uuid"] = str(uuid.uuid4())

    ip_hash = hash_ip(st.context.ip_address)
    user_agent = st.context.headers.get("User-Agent")

    visitor = VisitorRepository(db_session).get_or_create_by_uuid(
        st.session_state["anonymous_uuid"], ip_hash=ip_hash, user_agent=user_agent
    )
    return OwnerRef(kind="anonymous", id=visitor.id)
