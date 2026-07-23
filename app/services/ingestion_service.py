import os
import uuid

from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from sqlalchemy.orm import Session

from app.config import ALLOWED_UPLOAD_EXTENSIONS, CHUNK_OVERLAP, CHUNK_SIZE, MAX_UPLOAD_MB, STORAGE_DIR
from app.db.repositories import DocumentRepository
from app.owner import OwnerRef
from app.vector_store.chroma_store import DocumentVectorStore


class UploadValidationError(Exception):
    pass


def _validate_upload(file_name: str, file_bytes: bytes) -> None:
    ext = os.path.splitext(file_name)[1].lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        raise UploadValidationError(f"Unsupported file type: {ext}")
    if len(file_bytes) > MAX_UPLOAD_MB * 1024 * 1024:
        raise UploadValidationError(f"File exceeds {MAX_UPLOAD_MB}MB limit")


def _save_to_storage(owner: OwnerRef, document_id: int, file_name: str, file_bytes: bytes) -> str:
    owner_dir = os.path.join(STORAGE_DIR, owner.kind, str(owner.id))
    os.makedirs(owner_dir, exist_ok=True)
    path = os.path.join(owner_dir, f"{document_id}_{file_name}")
    with open(path, "wb") as f:
        f.write(file_bytes)
    return path


def ingest_pdf(
    db_session: Session,
    vector_store: DocumentVectorStore,
    owner: OwnerRef,
    file_name: str,
    file_bytes: bytes,
) -> int:
    _validate_upload(file_name, file_bytes)

    documents = DocumentRepository(db_session)
    document = documents.create(owner, file_name, storage_path="")
    db_session.flush()

    try:
        storage_path = _save_to_storage(owner, document.id, file_name, file_bytes)
        document.storage_path = storage_path

        pages = PyPDFLoader(storage_path).load()
        splitter = RecursiveCharacterTextSplitter(chunk_size=CHUNK_SIZE, chunk_overlap=CHUNK_OVERLAP)
        chunks = splitter.split_documents(pages)

        owner_metadata = owner.as_column_filter()
        for chunk in chunks:
            chunk.metadata["document_id"] = document.id
            chunk.metadata["source"] = file_name
            chunk.metadata.update(owner_metadata)

        vector_store.add_chunks(chunks)
        documents.update_status(document.id, "ready")
    except Exception:
        documents.update_status(document.id, "failed")
        raise

    return document.id
