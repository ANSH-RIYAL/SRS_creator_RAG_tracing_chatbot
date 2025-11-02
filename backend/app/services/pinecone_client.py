"""Pinecone client for vector store operations."""
from pinecone import Pinecone
from typing import List, Dict, Any, Optional
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)


class PineconeClient:
    """Client for Pinecone vector store operations."""
    
    def __init__(self):
        self.api_key = settings.PINECONE_API_KEY
        if not self.api_key:
            raise RuntimeError("PINECONE_API_KEY is required. Set it in configs/secrets.env")
        
        self.environment = settings.PINECONE_ENVIRONMENT
        self.index_name = settings.PINECONE_INDEX_NAME
        self.dimension = settings.EMBEDDING_DIMENSION
        
        # Initialize Pinecone client
        self.pc = Pinecone(api_key=self.api_key)
        self.index = self.pc.Index(self.index_name)
        
        logger.info(f"✅ Pinecone client initialized for index: {self.index_name}")
    
    def upsert_vectors(
        self,
        vectors: List[List[float]],
        metadata: List[Dict[str, Any]]
    ) -> None:
        """
        Upsert vectors to Pinecone index.
        
        Args:
            vectors: List of embedding vectors (768-dim each)
            metadata: List of metadata dicts with:
                - chunk_id (required - used as vector ID)
                - kb_item_id
                - user_id
                - project_id
                - chunk_index
                - source_file
                - embedding_model
        """
        if len(vectors) != len(metadata):
            raise ValueError(f"Vectors ({len(vectors)}) and metadata ({len(metadata)}) must have same length")
        
        # Prepare vectors for Pinecone upsert
        # Format: [(id, vector, metadata), ...]
        vectors_to_upsert = []
        for vec, meta in zip(vectors, metadata):
            chunk_id = str(meta.get("chunk_id", ""))
            if not chunk_id:
                logger.warning(f"Skipping vector with no chunk_id in metadata")
                continue
            
            # Use chunk_id as the vector ID
            vectors_to_upsert.append({
                "id": chunk_id,
                "values": list(map(float, vec)),
                "metadata": meta  # Pinecone stores metadata natively
            })
        
        if not vectors_to_upsert:
            logger.warning("No valid vectors to upsert")
            return
        
        # Batch upsert (Pinecone supports up to 100 vectors per batch)
        batch_size = 100
        total_upserted = 0
        
        for i in range(0, len(vectors_to_upsert), batch_size):
            batch = vectors_to_upsert[i:i + batch_size]
            try:
                self.index.upsert(vectors=batch)
                total_upserted += len(batch)
                logger.info(f"✅ Upserted batch {i//batch_size + 1}: {len(batch)} vectors")
            except Exception as e:
                logger.error(f"Failed to upsert batch {i//batch_size + 1}: {e}")
                raise
        
        logger.info(f"✅ Upserted {total_upserted} vectors to Pinecone index '{self.index_name}'")
    
    def search_vectors(
        self,
        query_vector: List[float],
        top_k: int = 5,
        filter_expression: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Search Pinecone index for similar vectors.
        
        Args:
            query_vector: Query embedding (768-dim)
            top_k: Number of results to return
            filter_expression: Metadata filter (e.g., "user_id = 'x' AND project_id = 'y'")
                Supports: user_id, project_id, kb_item_id
            
        Returns:
            List of dicts with:
                - metadata (chunk_id, kb_item_id, user_id, project_id, etc.)
                - score (similarity score)
        """
        # Parse filter expression into Pinecone filter dict
        filter_dict = {}
        if filter_expression:
            try:
                # Parse: "user_id = 'user_001' AND project_id = 'default-user_001'"
                parts = [p.strip() for p in filter_expression.split("AND")]
                for p in parts:
                    if "=" in p:
                        k, v = p.split("=", 1)
                        k = k.strip()
                        v = v.strip().strip('"').strip("'")
                        filter_dict[k] = v
            except Exception as e:
                logger.warning(f"Failed to parse filter_expression '{filter_expression}': {e}")
        
        # Perform search with metadata filter
        try:
            query_result = self.index.query(
                vector=list(map(float, query_vector)),
                top_k=top_k,
                include_metadata=True,
                filter=filter_dict if filter_dict else None
            )
            
            results: List[Dict[str, Any]] = []
            for match in query_result.matches:
                # Pinecone returns: match.id, match.score, match.metadata
                result = {
                    "metadata": {
                        "chunk_id": match.id,  # Vector ID is the chunk_id
                        **match.metadata  # All other metadata fields
                    },
                    "score": match.score if match.score else 0.0,
                    "distance": 1.0 - match.score if match.score else 1.0  # Convert similarity to distance
                }
                results.append(result)
            
            logger.info(f"✅ Found {len(results)} similar vectors in Pinecone")
            return results
            
        except Exception as e:
            logger.error(f"Failed to search Pinecone: {e}")
            return []


# Global client instance
_pinecone_client = None


def get_pinecone_client() -> PineconeClient:
    """Get global Pinecone client instance."""
    global _pinecone_client
    if _pinecone_client is None:
        _pinecone_client = PineconeClient()
    return _pinecone_client

