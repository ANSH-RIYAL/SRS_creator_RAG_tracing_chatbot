"""Vertex AI client for embeddings (vector search moved to Pinecone)."""
from typing import List
import logging
import os

from app.core.config import settings

logger = logging.getLogger(__name__)

# Set up credentials for Vertex AI
def _setup_credentials():
    """Set up Google application default credentials."""
    cred_path = settings.FIREBASE_CREDENTIALS_PATH
    
    # Check if credentials file exists
    if not os.path.exists(cred_path):
        # Try dev credentials
        dev_path = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "..", "firebase-credentials_dev.json")
        if os.path.exists(dev_path):
            cred_path = dev_path
            os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = cred_path
            logger.info(f"✅ Set GOOGLE_APPLICATION_CREDENTIALS to {cred_path}")
        else:
            logger.warning(f"Firebase credentials not found at {cred_path} or {dev_path}. Vertex AI may not work.")
    else:
        os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = cred_path

# Initialize credentials
_setup_credentials()


class VertexAIEmbeddingClient:
    """Client for Vertex AI Embeddings ONLY (vector search now uses Pinecone)."""
    
    def __init__(self):
        self.project_id = settings.PROJECT_ID
        self.location = settings.VERTEX_LOCATION
        self.embed_model = settings.VERTEX_EMBED_MODEL
        
        logger.info(f"✅ Vertex AI Embedding Client initialized (model: {self.embed_model})")
        
    def create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Create embeddings using Vertex AI Embedding API.
        
        Args:
            texts: List of text strings to embed
            
        Returns:
            List of embedding vectors (768-dim each)
        """
        try:
            import vertexai
            from vertexai.language_models import TextEmbeddingModel
            vertexai.init(project=self.project_id, location=self.location)
            model = TextEmbeddingModel.from_pretrained(self.embed_model)
            vectors: List[List[float]] = []
            # Batch embed in chunks to avoid payload limits
            batch_size = 32
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i+batch_size]
                resp = model.get_embeddings(batch)
                vectors.extend([e.values for e in resp])
            logger.info(f"Generated {len(vectors)} embeddings")
            return vectors
        except Exception as e:
            logger.error(f"Embedding generation failed: {e}")
            raise
    
    def create_query_embedding(self, query: str) -> List[float]:
        """Create embedding for a single query using Vertex AI SDK.
        
        Args:
            query: Query text string
            
        Returns:
            Embedding vector (768-dim)
        """
        try:
            import vertexai
            from vertexai.language_models import TextEmbeddingModel
            vertexai.init(project=self.project_id, location=self.location)
            model = TextEmbeddingModel.from_pretrained(self.embed_model)
            resp = model.get_embeddings([query])
            vector = resp[0].values
            logger.info("Generated query embedding")
            return vector
        except Exception as e:
            logger.error(f"Query embedding failed: {e}")
            raise


# Global client instance
_vertex_embedding_client = None


def get_vertex_embedding_client() -> VertexAIEmbeddingClient:
    """Get global Vertex AI embedding client instance."""
    global _vertex_embedding_client
    if _vertex_embedding_client is None:
        _vertex_embedding_client = VertexAIEmbeddingClient()
    return _vertex_embedding_client


# Backward compatibility alias (for gradual migration)
def get_vertex_client() -> VertexAIEmbeddingClient:
    """Get Vertex AI client (backward compatibility - now returns embedding client only)."""
    return get_vertex_embedding_client()
