#!/usr/bin/env python3
"""Test all vector search services step by step."""
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add backend to path
backend_path = Path(__file__).parent.parent / "backend"
sys.path.insert(0, str(backend_path))

# Load environment from secrets.env
secrets_path = Path(__file__).parent.parent / "configs" / "secrets.env"
load_dotenv(secrets_path)

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = '/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json'
os.environ['FIREBASE_CREDENTIALS_PATH'] = '/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json'
os.environ['FIREBASE_STORAGE_BUCKET'] = 'srs-creator-kb'

from app.core.config import settings
from app.services.vertex_ai_client import get_vertex_client
import vertexai
from vertexai.language_models import TextEmbeddingModel

print("🧪 Testing Vector Search Services")
print("=" * 60)

# Test 1: Embedding Generation
print("\n1️⃣ Testing Embedding Generation...")
try:
    vertexai.init(project=settings.PROJECT_ID, location=settings.VERTEX_LOCATION)
    model = TextEmbeddingModel.from_pretrained('text-embedding-004')
    test_embed = model.get_embeddings(['test embedding'])[0]
    print(f"   ✅ Embedding works: {len(test_embed.values)} dimensions")
    assert len(test_embed.values) == 768, "Expected 768 dimensions"
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 2: Index Access
print("\n2️⃣ Testing Index Access...")
try:
    client = get_vertex_client()
    index_name = client._resolve_index_name()
    if not index_name:
        print("   ❌ Index not found. Check VERTEX_INDEX_RESOURCE_NAME in secrets.env")
        sys.exit(1)
    print(f"   ✅ Index accessible: {index_name}")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 3: Vector Upsert (STREAM_UPDATE)
print("\n3️⃣ Testing Vector Upsert (STREAM_UPDATE)...")
try:
    test_vectors = [test_embed.values]
    test_metadata = [{
        "chunk_id": "test-chunk-001",
        "user_id": "user_001",
        "project_id": "default-user_001",
        "kb_item_id": "test-kb-001",
        "chunk_index": 0,
        "source_file": "test.txt"
    }]
    client.insert_vectors(test_vectors, test_metadata)
    print(f"   ✅ Upsert successful")
except Exception as e:
    error_str = str(e)
    if "BATCH_UPDATE" in error_str or "not supported" in error_str:
        print(f"   ❌ Index is BATCH_UPDATE - needs STREAM_UPDATE index")
        print(f"   Create index via: https://console.cloud.google.com/vertex-ai/matching-engine/indexes?project={settings.PROJECT_ID}")
    else:
        print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 4: Vector Search
print("\n4️⃣ Testing Vector Search...")
try:
    query_embed = model.get_embeddings(['query test'])[0]
    results = client.search_vectors(
        query_embed.values,
        top_k=5,
        filter_expression='user_id = "user_001" AND project_id = "default-user_001"'
    )
    print(f"   ✅ Search works: found {len(results)} results")
    if results:
        print(f"   ✅ First result metadata: {results[0].get('metadata', {})}")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

# Test 5: Endpoint Access
print("\n5️⃣ Testing Index Endpoint...")
try:
    endpoint_name, deployed_id = client._resolve_endpoint_and_deployed()
    if not endpoint_name or not deployed_id:
        print("   ❌ Endpoint not found. Check VERTEX_INDEX_ENDPOINT_RESOURCE_NAME in secrets.env")
        print("   Create endpoint via: https://console.cloud.google.com/vertex-ai/matching-engine/index-endpoints?project={settings.PROJECT_ID}")
        sys.exit(1)
    print(f"   ✅ Endpoint accessible: {endpoint_name}")
    print(f"   ✅ Deployed index ID: {deployed_id}")
except Exception as e:
    print(f"   ❌ Failed: {e}")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ All vector search services working!")
print("=" * 60)

