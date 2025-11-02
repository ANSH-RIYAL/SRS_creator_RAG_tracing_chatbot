"""Vertex AI client for embeddings and vector search."""
from google.cloud import aiplatform
from google.cloud.aiplatform import MatchingEngineIndex, MatchingEngineIndexEndpoint
from google.cloud import aiplatform_v1
from typing import List, Dict, Any, Optional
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

# Initialize Vertex AI
try:
    aiplatform.init(project=settings.PROJECT_ID, location=settings.VERTEX_LOCATION)
    logger.info(f"✅ Vertex AI initialized for project: {settings.PROJECT_ID}")
except Exception as e:
    logger.warning(f"Vertex AI initialization warning: {e}")


class VertexAIClient:
    """Client for Vertex AI operations."""
    
    def __init__(self):
        self.project_id = settings.PROJECT_ID
        self.location = settings.VERTEX_LOCATION
        self.index_id = settings.VERTEX_INDEX_ID
        self.embed_model = settings.VERTEX_EMBED_MODEL
        self.index_resource_name = settings.VERTEX_INDEX_RESOURCE_NAME
        self.index_endpoint_resource_name = settings.VERTEX_INDEX_ENDPOINT_RESOURCE_NAME

    def _resolve_index_name(self) -> Optional[str]:
        if self.index_resource_name:
            return self.index_resource_name
        try:
            client = aiplatform_v1.IndexServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )
            parent = f"projects/{self.project_id}/locations/{self.location}"
            for idx in client.list_indexes(parent=parent):
                if idx.display_name == self.index_id or idx.name.endswith(self.index_id):
                    return idx.name
        except Exception as e:
            logger.warning(f"Failed to resolve index name: {e}")
        return None

    def _resolve_endpoint_and_deployed(self) -> (Optional[str], Optional[str]):
        """Resolve endpoint and deployed index ID.
        
        Returns:
            Tuple of (public_endpoint_domain, deployed_index_id)
            For MatchService, we need the public endpoint domain, not resource name.
        """
        if self.index_endpoint_resource_name:
            try:
                ep_client = aiplatform_v1.IndexEndpointServiceClient(
                    client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
                )
                ep = ep_client.get_index_endpoint(name=self.index_endpoint_resource_name)
                deployed_id = ep.deployed_indexes[0].id if ep.deployed_indexes else None
                # Return resource name (MatchService will use it correctly)
                return self.index_endpoint_resource_name, deployed_id
            except Exception as e:
                logger.warning(f"Failed to get endpoint by configured name: {e}")
        try:
            ep_client = aiplatform_v1.IndexEndpointServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )
            parent = f"projects/{self.project_id}/locations/{self.location}"
            for ep in ep_client.list_index_endpoints(parent=parent):
                if ep.display_name == f"{self.index_id}-endpoint" or self.index_id in ep.display_name:
                    deployed_id = ep.deployed_indexes[0].id if ep.deployed_indexes else None
                    return ep.name, deployed_id
        except Exception as e:
            logger.warning(f"Failed to resolve index endpoint: {e}")
        return None, None
        
    def create_embeddings(self, texts: List[str]) -> List[List[float]]:
        """Create embeddings using Vertex AI Embedding API (official SDK)."""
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
        """Create embedding for a single query using Vertex AI SDK."""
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
    
    def insert_vectors(self, vectors: List[List[float]], metadata: List[Dict[str, Any]]):
        """Insert vectors into Vertex AI Vector Search index.
        
        Args:
            vectors: List of embedding vectors
            metadata: List of metadata dictionaries for each vector
        
        TODO: Add nightly cron job to backup vectors using BATCH_UPDATE method:
        - Export all vectors from STREAM_UPDATE index
        - Format as JSONL files
        - Upload to Cloud Storage
        - Optionally create/update a BATCH_UPDATE index as backup
        - This provides redundancy and faster rebuilds if needed
        """
        try:
            index_name = self._resolve_index_name()
            if not index_name:
                raise RuntimeError("Vertex AI index resource not found. Set VERTEX_INDEX_RESOURCE_NAME or ensure display name matches.")

            # Initialize IndexServiceClient with correct region endpoint
            index_client = aiplatform_v1.IndexServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )
            datapoints: List[aiplatform_v1.IndexDatapoint] = []
            for vec, meta in zip(vectors, metadata):
                # Store metadata in datapoint_id format: chunk_id|kb_item_id|user_id|project_id for filtering and retrieval
                chunk_id = str(meta.get("chunk_id", ""))
                kb_item_id = str(meta.get("kb_item_id", ""))
                user_id = str(meta.get("user_id", ""))
                project_id = str(meta.get("project_id", ""))
                datapoint_id = f"{chunk_id}|{kb_item_id}|{user_id}|{project_id}" if chunk_id else str(meta.get("kb_item_id", ""))
                
                dp = aiplatform_v1.IndexDatapoint(
                    datapoint_id=datapoint_id,
                    feature_vector=list(map(float, vec))
                )
                datapoints.append(dp)

            req = aiplatform_v1.UpsertDatapointsRequest(
                index=index_name,
                datapoints=datapoints
            )
            index_client.upsert_datapoints(request=req)
            logger.info(f"✅ Upserted {len(datapoints)} datapoints into {index_name}")
            
        except Exception as e:
            logger.error(f"Failed to insert vectors: {e}")
            raise
    
    def search_vectors(self, query_vector: List[float], top_k: int = 5, filter_expression: Optional[str] = None) -> List[Dict[str, Any]]:
        """Search for similar vectors in the index.
        
        Args:
            query_vector: Query embedding vector
            top_k: Number of results to return
            
        Returns:
            List of similar vectors with metadata
        """
        try:
            endpoint_name, deployed_id = self._resolve_endpoint_and_deployed()
            if not endpoint_name or not deployed_id:
                raise RuntimeError("Vertex AI index endpoint or deployed index not found.")

            # Get public endpoint domain for MatchService
            ep_client = aiplatform_v1.IndexEndpointServiceClient(
                client_options={"api_endpoint": f"{self.location}-aiplatform.googleapis.com"}
            )
            ep = ep_client.get_index_endpoint(name=endpoint_name)
            public_domain = ep.public_endpoint_domain_name
            
            if not public_domain:
                raise RuntimeError("Endpoint does not have a public domain name. Wait for deployment to complete.")

            # MatchService: Use public domain for client endpoint, resource name for request
            match_client = aiplatform_v1.MatchServiceClient(
                client_options={"api_endpoint": public_domain}
            )

            # Parse filter expression for client-side filtering
            filter_dict = {}
            if filter_expression:
                try:
                    parts = [p.strip() for p in filter_expression.split("AND")]
                    for p in parts:
                        if "=" in p:
                            k, v = p.split("=", 1)
                            k = k.strip()
                            v = v.strip().strip('"')
                            filter_dict[k] = v
                except Exception as pe:
                    logger.warning(f"Failed to parse filter_expression '{filter_expression}': {pe}")

            query = aiplatform_v1.FindNeighborsRequest.Query(
                datapoint=aiplatform_v1.IndexDatapoint(
                    feature_vector=list(map(float, query_vector))
                ),
                neighbor_count=top_k * 2  # Get more results to filter client-side
            )

            # MatchService request: use resource name, not public domain
            request = aiplatform_v1.FindNeighborsRequest(
                index_endpoint=endpoint_name,  # Resource name: projects/.../indexEndpoints/...
                deployed_index_id=deployed_id,
                queries=[query]
            )

            resp = match_client.find_neighbors(request=request)
            results: List[Dict[str, Any]] = []
            if resp.nearest_neighbors:
                for nn in resp.nearest_neighbors[0].neighbors:
                    # Parse datapoint_id: chunk_id|kb_item_id|user_id|project_id (new format)
                    # Backward compat: chunk_id|user_id|project_id (old format)
                    datapoint_id = nn.datapoint.datapoint_id
                    parts = datapoint_id.split("|")
                    if len(parts) == 4:
                        # New format: chunk_id|kb_item_id|user_id|project_id
                        meta = {
                            "chunk_id": parts[0],
                            "kb_item_id": parts[1],
                            "user_id": parts[2],
                            "project_id": parts[3]
                        }
                    elif len(parts) == 3:
                        # Old format: chunk_id|user_id|project_id (no kb_item_id)
                        meta = {
                            "chunk_id": parts[0],
                            "kb_item_id": "",  # Will need to fetch from Firestore
                            "user_id": parts[1],
                            "project_id": parts[2]
                        }
                    else:
                        # Fallback: treat entire string as chunk_id
                        meta = {
                            "chunk_id": datapoint_id,
                            "kb_item_id": "",
                            "user_id": "",
                            "project_id": ""
                        }
                    
                    # Client-side filtering
                    matches = True
                    for k, v in filter_dict.items():
                        if meta.get(k) != v:
                            matches = False
                            break
                    
                    if matches:
                        results.append({
                            "metadata": meta,
                            "distance": nn.distance
                        })
                    
                    if len(results) >= top_k:
                        break
            
            logger.info(f"✅ Found {len(results)} neighbors (filtered from {len(resp.nearest_neighbors[0].neighbors) if resp.nearest_neighbors else 0})")
            return results
            
        except Exception as e:
            logger.error(f"Failed to search vectors: {e}")
            return []
    
    def get_index(self) -> Optional[MatchingEngineIndex]:
        """Get the Vector Search index."""
        try:
            index = MatchingEngineIndex(
                index_name=self.index_id,
                project=settings.PROJECT_ID,
                location=self.location
            )
            return index
        except Exception as e:
            logger.error(f"Failed to get index: {e}")
            return None
    
    def get_index_endpoint(self) -> Optional[MatchingEngineIndexEndpoint]:
        """Get the Vector Search index endpoint."""
        try:
            # Index endpoint name
            endpoint_name = f"{self.index_id}-endpoint"
            
            endpoint = MatchingEngineIndexEndpoint(
                index_endpoint_name=endpoint_name,
                project=settings.PROJECT_ID,
                location=self.location
            )
            return endpoint
        except Exception as e:
            logger.error(f"Failed to get index endpoint: {e}")
            return None


# Global client instance
_vertex_client = None


def get_vertex_client() -> VertexAIClient:
    """Get global Vertex AI client instance."""
    global _vertex_client
    if _vertex_client is None:
        _vertex_client = VertexAIClient()
    return _vertex_client
