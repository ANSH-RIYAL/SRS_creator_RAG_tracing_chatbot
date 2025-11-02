"""Setup script to create Pinecone index for RAG system."""
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent / "backend"))

from dotenv import load_dotenv

# Load secrets.env
secrets_path = Path(__file__).parent.parent / "configs" / "secrets.env"
if secrets_path.exists():
    load_dotenv(secrets_path)
else:
    print(f"⚠️  secrets.env not found at {secrets_path}")
    sys.exit(1)

# Set environment variables
os.environ.setdefault("PINECONE_API_KEY", os.getenv("PINECONE_API_KEY", ""))
os.environ.setdefault("PINECONE_ENVIRONMENT", os.getenv("PINECONE_ENVIRONMENT", "us-east-1"))
os.environ.setdefault("PINECONE_INDEX_NAME", os.getenv("PINECONE_INDEX_NAME", "srs-kb-index"))
os.environ.setdefault("EMBEDDING_DIMENSION", os.getenv("EMBEDDING_DIMENSION", "768"))

from app.core.config import settings

try:
    from pinecone import Pinecone, ServerlessSpec
    
    def create_pinecone_index():
        """Create Pinecone index if it doesn't exist."""
        print("🔧 Setting up Pinecone index...")
        print(f"   API Key: {settings.PINECONE_API_KEY[:20]}...")
        print(f"   Environment: {settings.PINECONE_ENVIRONMENT}")
        print(f"   Index Name: {settings.PINECONE_INDEX_NAME}")
        print(f"   Dimension: {settings.EMBEDDING_DIMENSION}")
        
        pc = Pinecone(api_key=settings.PINECONE_API_KEY)
        
        # Check if index exists
        try:
            existing_indexes = [idx.name for idx in pc.list_indexes()]
        except Exception as e:
            print(f"   ❌ Failed to list indexes: {e}")
            sys.exit(1)
        
        if settings.PINECONE_INDEX_NAME in existing_indexes:
            print(f"   ✅ Index '{settings.PINECONE_INDEX_NAME}' already exists")
            # Show index stats
            try:
                index = pc.Index(settings.PINECONE_INDEX_NAME)
                stats = index.describe_index_stats()
                print(f"   📊 Index stats: {stats.total_vector_count} vectors")
            except:
                pass
            return
        
        # Create index
        print(f"   🔨 Creating Pinecone index: {settings.PINECONE_INDEX_NAME}")
        try:
            pc.create_index(
                name=settings.PINECONE_INDEX_NAME,
                dimension=settings.EMBEDDING_DIMENSION,
                metric="cosine",  # Cosine similarity
                spec=ServerlessSpec(
                    cloud="aws",
                    region=settings.PINECONE_ENVIRONMENT
                )
            )
            print(f"   ✅ Index '{settings.PINECONE_INDEX_NAME}' created successfully")
        except Exception as e:
            print(f"   ❌ Failed to create index: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)
    
    if __name__ == "__main__":
        create_pinecone_index()
        
except ImportError:
    print("❌ pinecone-client not installed")
    print("   Install: pip install pinecone-client")
    sys.exit(1)

