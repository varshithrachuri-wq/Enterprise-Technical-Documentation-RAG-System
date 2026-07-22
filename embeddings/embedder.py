import logging
from sentence_transformers import SentenceTransformer
from config.config import Config

logger = logging.getLogger("Embedder")

class Embedder:
    _instance = None

    def __new__(cls, *args, **kwargs):
        """Implements singleton pattern so embedding model is loaded only once."""
        if cls._instance is None:
            cls._instance = super(Embedder, cls).__new__(cls)
            cls._instance.model = None
        return cls._instance

    def __init__(self):
        # Prevent re-initialization if already loaded
        if self.model is not None:
            return
            
        model_name = Config.EMBEDDING_MODEL_NAME
        logger.info(f"Loading embedding model: {model_name}...")
        try:
            # Loads on GPU if available, else CPU
            self.model = SentenceTransformer(model_name)
            logger.info("Embedding model loaded successfully.")
        except Exception as e:
            logger.error(f"Error loading embedding model '{model_name}': {str(e)}")
            raise e

    def embed_query(self, query: str) -> list[float]:
        """Generates embedding for a single text query."""
        if not query:
            return []
        try:
            embedding = self.model.encode(query, show_progress_bar=False)
            return embedding.tolist()
        except Exception as e:
            logger.error(f"Error generating query embedding: {str(e)}")
            raise e

    def embed_documents(self, documents: list[str]) -> list[list[float]]:
        """Generates embeddings for a list of document chunks."""
        if not documents:
            return []
        try:
            embeddings = self.model.encode(documents, show_progress_bar=False, batch_size=32)
            return embeddings.tolist()
        except Exception as e:
            logger.error(f"Error generating document embeddings: {str(e)}")
            raise e

    def get_embedding_dimension(self) -> int:
        """Returns the size of the embedding vectors."""
        if self.model:
            return self.model.get_sentence_embedding_dimension()
        return 384  # Default for all-MiniLM-L6-v2
