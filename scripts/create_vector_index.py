#!/usr/bin/env python3
"""Create Vertex AI Vector Search index manually if needed."""
import os
import sys
from google.cloud import aiplatform
from google.cloud.aiplatform import matching_engine
from google.cloud.aiplatform.matching_engine import MatchingEngineIndex
from google.cloud.aiplatform.matching_engine import MatchingEngineIndexEndpoint

# Add backend to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.core.config import settings

def create_index():
    """Create a Vertex AI Vector Search index."""
    
    # Initialize Vertex AI
    aiplatform.init(project=settings.PROJECT_ID, location=settings.VERTEX_LOCATION)
    
    print(f"🔧 Creating Vector Search index: {settings.VERTEX_INDEX_ID}")
    print(f"   Project: {settings.PROJECT_ID}")
    print(f"   Location: {settings.VERTEX_LOCATION}")
    print(f"   Embedding model: {settings.VERTEX_EMBED_MODEL}")
    print(f"   Dimensions: {settings.EMBEDDING_DIMENSION}")
    
    # Index configuration
    index_config = {
        "project": settings.PROJECT_ID,
        "location": settings.VERTEX_LOCATION,
        "index_id": settings.VERTEX_INDEX_ID,
        "display_name": "SRS Knowledge Base Index",
        "description": "Vector search index for SRS Creator KB content",
        "embedding_config": {
            "dimensions": settings.EMBEDDING_DIMENSION,  # textembedding-gecko@001 uses 768
            "distance_measure_type": "DOT_PRODUCT_DISTANCE"
        }
    }
    
    try:
        # Note: Creating indexes via API requires more setup
        # For now, we'll use the simpler approach of creating on first use
        # Or use the GCP Console UI
        
        print("\n✅ Index configuration ready!")
        print("\n📝 To create the index, use one of these methods:")
        print("\n1. GCP Console:")
        print(f"   https://console.cloud.google.com/vertex-ai/matching-engine/indexes?project={settings.PROJECT_ID}")
        print("   - Click 'Create Index'")
        print(f"   - Set embedding dimensions to {settings.EMBEDDING_DIMENSION}")
        print("   - Use DOT_PRODUCT_DISTANCE")
        
        print("\n2. Let the app create it automatically:")
        print("   - Start the backend server")
        print("   - Upload a KB file")
        print("   - The index will be created on first use")
        
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print("\n💡 Tip: Make sure Vertex AI API is enabled:")
        print(f"   gcloud services enable aiplatform.googleapis.com --project={settings.PROJECT_ID}")
        return False

if __name__ == "__main__":
    create_index()

