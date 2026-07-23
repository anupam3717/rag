import hashlib
import os

from dotenv import load_dotenv

load_dotenv()

# --- MySQL ---
MYSQL_HOST = os.environ["MYSQL_HOST"]
MYSQL_PORT = os.environ.get("MYSQL_PORT", "3306")
MYSQL_USER = os.environ["MYSQL_USER"]
MYSQL_PASSWORD = os.environ["MYSQL_PASSWORD"]
MYSQL_DATABASE = os.environ["MYSQL_DATABASE"]

DATABASE_URL = (
    f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}"
    f"@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
)

# --- Model provider ---
MODEL_PROVIDER = os.environ.get("MODEL_PROVIDER", "openai")
CHAT_MODEL_NAME = os.environ.get("CHAT_MODEL_NAME", "gpt-4o-mini")

# --- Vector store / RAG ---
CHROMA_PERSIST_DIRECTORY = "./chroma_db"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
RETRIEVAL_K = 4
RELEVANCE_SCORE_THRESHOLD = 0.5

# --- Chat history ---
RECENT_MESSAGES_COUNT = 15
SUMMARY_MESSAGE_THRESHOLD = 20

# --- Uploads ---
STORAGE_DIR = "./storage/pdfs"
MAX_UPLOAD_MB = 20
ALLOWED_UPLOAD_EXTENSIONS = {".pdf"}

# --- Privacy ---
IP_HASH_SALT = os.environ.get("IP_HASH_SALT", "change-me-in-prod")


def hash_ip(ip_address: str | None) -> str | None:
    if not ip_address:
        return None
    return hashlib.sha256(f"{IP_HASH_SALT}:{ip_address}".encode()).hexdigest()
