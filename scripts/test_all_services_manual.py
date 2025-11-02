#!/usr/bin/env python3
"""
Manual testing of all services that backend uses:
1. Firestore (database)
2. Cloud Storage (file storage)
3. Vertex AI Vector Search (RAG/vectors)
4. Vertex AI Embeddings
5. Gemini LLM

This verifies each service works independently before testing backend API.
"""
import os
import sys
import json
import uuid
from pathlib import Path
from dotenv import load_dotenv

# Load environment
secrets_path = Path(__file__).parent.parent / "configs" / "secrets.env"
load_dotenv(secrets_path)

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = '/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json'

print("🔍 Manual Service Testing")
print("=" * 70)
print("Testing each service that backend API depends on")
print("=" * 70)

# Test 1: Firestore
print("\n1️⃣ TESTING FIRESTORE (Database)")
print("-" * 70)
try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    
    if not firebase_admin._apps:
        cred = credentials.Certificate(os.environ['GOOGLE_APPLICATION_CREDENTIALS'])
        firebase_admin.initialize_app(cred)
    
    db = firestore.client()
    
    # Test write
    test_project_id = "test-project-manual"
    test_doc_ref = db.collection('projects').document(test_project_id)
    test_data = {
        "name": "Manual Test Project",
        "user_id": "user_001",
        "created_at": firestore.SERVER_TIMESTAMP
    }
    test_doc_ref.set(test_data)
    print("   ✅ Firestore WRITE: Success")
    
    # Test read
    doc = test_doc_ref.get()
    assert doc.exists, "Document should exist"
    print(f"   ✅ Firestore READ: Success (doc ID: {doc.id})")
    
    # Test delete
    test_doc_ref.delete()
    deleted_doc = test_doc_ref.get()
    assert not deleted_doc.exists, "Document should be deleted"
    print("   ✅ Firestore DELETE: Success")
    
except Exception as e:
    print(f"   ❌ Firestore FAILED: {e}")
    sys.exit(1)

# Test 2: Cloud Storage
print("\n2️⃣ TESTING CLOUD STORAGE (File Storage)")
print("-" * 70)
try:
    from google.cloud import storage
    
    bucket_name = os.getenv('FIREBASE_STORAGE_BUCKET', 'srs-creator-kb')
    client = storage.Client()
    bucket = client.bucket(bucket_name)
    
    # Test upload
    test_file_content = b"test file content for manual verification"
    test_blob_name = f"test/manual_test_{uuid.uuid4()}.txt"
    blob = bucket.blob(test_blob_name)
    blob.upload_from_string(test_file_content, content_type="text/plain")
    print(f"   ✅ Storage UPLOAD: Success (path: {test_blob_name})")
    
    # Test download
    downloaded = blob.download_as_bytes()
    assert downloaded == test_file_content, "Downloaded content should match"
    print("   ✅ Storage DOWNLOAD: Success")
    
    # Test delete
    blob.delete()
    print("   ✅ Storage DELETE: Success")
    
except Exception as e:
    print(f"   ❌ Cloud Storage FAILED: {e}")
    sys.exit(1)

# Test 3: Vertex AI Embeddings
print("\n3️⃣ TESTING VERTEX AI EMBEDDINGS")
print("-" * 70)
try:
    import vertexai
    from vertexai.language_models import TextEmbeddingModel
    
    project_id = os.getenv('PROJECT_ID', 'srs-creator')
    location = os.getenv('VERTEX_LOCATION', 'us-central1')
    
    vertexai.init(project=project_id, location=location)
    model = TextEmbeddingModel.from_pretrained('text-embedding-004')
    
    # Test single embedding
    test_text = "This is a test query for manual verification"
    embedding = model.get_embeddings([test_text])[0]
    assert len(embedding.values) == 768, f"Expected 768 dims, got {len(embedding.values)}"
    print(f"   ✅ Embedding generation: Success ({len(embedding.values)} dimensions)")
    
    # Test batch embedding
    test_texts = ["text 1", "text 2", "text 3"]
    embeddings = model.get_embeddings(test_texts)
    assert len(embeddings) == 3, f"Expected 3 embeddings, got {len(embeddings)}"
    print(f"   ✅ Batch embedding: Success ({len(embeddings)} embeddings)")
    
    test_embedding = embedding.values
    
except Exception as e:
    print(f"   ❌ Vertex AI Embeddings FAILED: {e}")
    sys.exit(1)

# Test 4: Vertex AI Vector Search - Upsert
print("\n4️⃣ TESTING VERTEX AI VECTOR SEARCH - UPSERT")
print("-" * 70)
try:
    from google.cloud import aiplatform_v1
    
    index_resource = os.getenv('VERTEX_INDEX_RESOURCE_NAME')
    if not index_resource:
        print("   ❌ VERTEX_INDEX_RESOURCE_NAME not set in secrets.env")
        sys.exit(1)
    
    index_client = aiplatform_v1.IndexServiceClient(
        client_options={"api_endpoint": f"{location}-aiplatform.googleapis.com"}
    )
    
    # Create test datapoint
    test_chunk_id = f"test-chunk-{uuid.uuid4()}"
    test_datapoint = aiplatform_v1.IndexDatapoint(
        datapoint_id=f"{test_chunk_id}|user_001|default-user_001",
        feature_vector=[float(x) for x in test_embedding[:768]]  # Ensure 768 dims
    )
    
    request = aiplatform_v1.UpsertDatapointsRequest(
        index=index_resource,
        datapoints=[test_datapoint]
    )
    
    response = index_client.upsert_datapoints(request=request)
    print(f"   ✅ Vector UPSERT: Success (datapoint_id: {test_chunk_id})")
    
except Exception as e:
    error_str = str(e)
    if "BATCH_UPDATE" in error_str or "not supported" in error_str:
        print(f"   ❌ Vector UPSERT FAILED: Index is not STREAM_UPDATE")
    elif "not found" in error_str or "not active" in error_str:
        print(f"   ❌ Vector UPSERT FAILED: Index not deployed yet")
    else:
        print(f"   ❌ Vector UPSERT FAILED: {e}")
    sys.exit(1)

# Test 5: Vertex AI Vector Search - Query
print("\n5️⃣ TESTING VERTEX AI VECTOR SEARCH - QUERY")
print("-" * 70)
try:
    endpoint_resource = os.getenv('VERTEX_INDEX_ENDPOINT_RESOURCE_NAME')
    if not endpoint_resource:
        print("   ❌ VERTEX_INDEX_ENDPOINT_RESOURCE_NAME not set")
        sys.exit(1)
    
    # Get deployed index ID
    endpoint_client = aiplatform_v1.IndexEndpointServiceClient(
        client_options={"api_endpoint": f"{location}-aiplatform.googleapis.com"}
    )
    endpoint = endpoint_client.get_index_endpoint(name=endpoint_resource)
    
    if not endpoint.deployed_indexes:
        print("   ❌ No deployed indexes found on endpoint")
        sys.exit(1)
    
    deployed_id = endpoint.deployed_indexes[0].id
    print(f"   ℹ️  Using deployed index ID: {deployed_id}")
    
    # Get public endpoint domain for MatchService
    public_domain = endpoint.public_endpoint_domain_name
    if not public_domain:
        print("   ❌ Endpoint does not have public domain name")
        sys.exit(1)
    
    print(f"   ℹ️  Public endpoint domain: {public_domain}")
    
    # Query - MatchService needs public domain
    match_client = aiplatform_v1.MatchServiceClient(
        client_options={"api_endpoint": public_domain}
    )
    
    query = aiplatform_v1.FindNeighborsRequest.Query(
        datapoint=aiplatform_v1.IndexDatapoint(
            feature_vector=[float(x) for x in test_embedding[:768]]
        ),
        neighbor_count=5
    )
    
    request = aiplatform_v1.FindNeighborsRequest(
        index_endpoint=public_domain,  # Use public domain, not resource name
        deployed_index_id=deployed_id,
        queries=[query]
    )
    
    response = match_client.find_neighbors(request=request)
    
    if response.nearest_neighbors and len(response.nearest_neighbors) > 0:
        neighbors = response.nearest_neighbors[0].neighbors
        print(f"   ✅ Vector SEARCH: Success (found {len(neighbors)} neighbors)")
        if neighbors:
            print(f"   ℹ️  First result datapoint_id: {neighbors[0].datapoint.datapoint_id}")
    else:
        print("   ⚠️  Vector SEARCH: No neighbors found (index might be empty)")
    
except Exception as e:
    print(f"   ❌ Vector SEARCH FAILED: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 6: Gemini LLM
print("\n6️⃣ TESTING GEMINI LLM")
print("-" * 70)
try:
    from vertexai.preview.generative_models import GenerativeModel
    
    # Try different model names
    model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
    model = None
    model_name_used = None
    
    for name in model_names:
        try:
            model = GenerativeModel(name)
            model_name_used = name
            break
        except:
            continue
    
    if not model:
        print("   ❌ Could not initialize any Gemini model")
        sys.exit(1)
    
    response = model.generate_content("Say 'Hello' in one word.")
    answer = response.text.strip()
    print(f"   ✅ Gemini LLM: Success (model: {model_name_used})")
    print(f"   ℹ️  Test response: '{answer}'")
    
except Exception as e:
    print(f"   ❌ Gemini LLM FAILED: {e}")
    sys.exit(1)

# Summary
print("\n" + "=" * 70)
print("✅ ALL SERVICES WORKING!")
print("=" * 70)
print("\nServices verified:")
print("  ✅ Firestore: Write/Read/Delete")
print("  ✅ Cloud Storage: Upload/Download/Delete")
print("  ✅ Vertex AI Embeddings: Single & Batch")
print("  ✅ Vertex AI Vector Search: Upsert & Query")
print("  ✅ Gemini LLM: Response generation")
print("\n🎯 Backend API should work correctly with these services!")
print("=" * 70)

