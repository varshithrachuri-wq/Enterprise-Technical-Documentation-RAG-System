import os
import logging
from dotenv import load_dotenv

# Set up logging configuration
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger("RAGConfig")

# Load environment variables
load_dotenv()

class Config:
    # LLM Settings
    GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
    EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "all-MiniLM-L6-v2")
    
    # Path Settings
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    SQLITE_DB_PATH = os.path.join(BASE_DIR, os.getenv("SQLITE_DB_PATH", "data/db/enterprise_rag.db"))
    UPLOAD_DIR = os.path.join(BASE_DIR, os.getenv("UPLOAD_DIR", "data/uploads"))
    VECTOR_DB_DIR = os.path.join(BASE_DIR, os.getenv("VECTOR_DB_DIR", "data/vector_db"))
    
    # AWS Settings
    USE_S3_STORAGE = os.getenv("USE_S3_STORAGE", "False").lower() in ("true", "1", "yes")
    AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID", "")
    AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY", "")
    AWS_DEFAULT_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
    AWS_S3_BUCKET_NAME = os.getenv("AWS_S3_BUCKET_NAME", "")
    
    # Security Settings
    APP_SECRET_KEY = os.getenv("APP_SECRET_KEY", "supersecretkeyforenterpriseragsystem")
    
    @classmethod
    def initialize_directories(cls):
        """Creates the database, uploads, and vector store directories if they do not exist."""
        for path in [os.path.dirname(cls.SQLITE_DB_PATH), cls.UPLOAD_DIR, cls.VECTOR_DB_DIR]:
            if path and not os.path.exists(path):
                try:
                    os.makedirs(path, exist_ok=True)
                    logger.info(f"Created directory: {path}")
                except Exception as e:
                    logger.error(f"Failed to create directory {path}: {str(e)}")

# Initialize directories on configuration import
Config.initialize_directories()
