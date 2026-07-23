import streamlit as st

from app.db.engine import get_session
from app.db.repositories import MessageRepository, SessionRepository
from app.llm.factory import get_chat_model, get_embedding_model
from app.services import auth_service, chat_service, identity_service, ingestion_service
from app.vector_store.chroma_store import DocumentVectorStore

st.set_page_config(page_title="RAG Chat", page_icon="📄")
st.title("📄 RAG Chat")


@st.cache_resource
def get_vector_store() -> DocumentVectorStore:
    return DocumentVectorStore(get_embedding_model())


@st.cache_resource
def get_llm():
    return get_chat_model()


vector_store = get_vector_store()
llm = get_llm()


def render_auth_sidebar(db_session, owner) -> None:
    st.header("Account")
    if st.session_state.get("app_user"):
        st.write(f"Logged in as **{st.session_state['app_user']['username']}**")
        if st.button("Log out"):
            del st.session_state["app_user"]
            st.rerun()
        return

    login_tab, signup_tab = st.tabs(["Log in", "Sign up"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username", key="login_username")
            password = st.text_input("Password", type="password", key="login_password")
            if st.form_submit_button("Log in"):
                user = auth_service.login(db_session, username, password)
                if user is None:
                    st.error("Invalid username or password")
                else:
                    if owner.kind == "anonymous":
                        auth_service.migrate_anonymous_to_user(
                            db_session, vector_store, owner.id, user.id
                        )
                    st.session_state["app_user"] = {"id": user.id, "username": user.username}
                    st.rerun()

    with signup_tab:
        with st.form("signup_form"):
            username = st.text_input("Username", key="signup_username")
            email = st.text_input("Email", key="signup_email")
            password = st.text_input("Password", type="password", key="signup_password")
            if st.form_submit_button("Sign up"):
                try:
                    user = auth_service.signup(db_session, username, email, password)
                except ValueError as e:
                    st.error(str(e))
                else:
                    if owner.kind == "anonymous":
                        auth_service.migrate_anonymous_to_user(
                            db_session, vector_store, owner.id, user.id
                        )
                    st.session_state["app_user"] = {"id": user.id, "username": user.username}
                    st.rerun()


def render_upload_sidebar(db_session, owner) -> None:
    st.divider()
    st.subheader("Upload a PDF")
    uploaded = st.file_uploader("Choose a PDF", type=["pdf"], label_visibility="collapsed")
    if uploaded is not None and st.button("Ingest"):
        try:
            ingestion_service.ingest_pdf(
                db_session, vector_store, owner, uploaded.name, uploaded.getvalue()
            )
        except ingestion_service.UploadValidationError as e:
            st.error(str(e))
        else:
            st.success(f"Ingested {uploaded.name}")


def render_chat(db_session, owner) -> None:
    chat_session = SessionRepository(db_session).get_or_create_active_session(owner)
    history = MessageRepository(db_session).get_recent(chat_session.id, limit=100)

    for message in history:
        with st.chat_message(message.role):
            st.markdown(message.content)

    if question := st.chat_input("Ask me anything..."):
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking..."):
                answer = chat_service.handle_question(
                    db_session, llm, vector_store, owner, question
                )
                st.markdown(answer)


with get_session() as session:
    current_owner = identity_service.resolve_owner(session)

    with st.sidebar:
        render_auth_sidebar(session, current_owner)
        render_upload_sidebar(session, current_owner)

    render_chat(session, current_owner)
