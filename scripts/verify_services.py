#!/usr/bin/env python3
"""Verify all GCP services are enabled and working."""
import os
import sys
import json
from pathlib import Path

# Set up path
CRED_PATH = Path(__file__).parent.parent / "firebase-credentials_dev.json"
if not CRED_PATH.exists():
    CRED_PATH = Path(__file__).parent.parent.parent / "firebase-credentials_dev.json"

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(CRED_PATH)

# Load credentials
with open(CRED_PATH) as f:
    creds = json.load(f)
    PROJECT_ID = creds['project_id']
    SA_EMAIL = creds['client_email']

print("🔍 Verifying GCP Services")
print("=" * 60)
print(f"Project: {PROJECT_ID}")
print(f"Service Account: {SA_EMAIL}")
print(f"Credentials: {CRED_PATH}")
print()

# Test 1: Firebase Admin (Firestore + Storage)
print("1️⃣ Testing Firebase Admin SDK...")
try:
    import firebase_admin
    from firebase_admin import credentials, firestore, storage
    
    if not firebase_admin._apps:
        cred = credentials.Certificate(str(CRED_PATH))
        app = firebase_admin.initialize_app(cred, {
            'projectId': PROJECT_ID
        })
    else:
        app = firebase_admin.get_app()
    
    print("   ✅ Firebase Admin initialized")
    
    # Test Firestore
    db = firestore.client()
    test_ref = db.collection('_test_connection').document('test')
    test_ref.set({'test': True, 'timestamp': firestore.SERVER_TIMESTAMP})
    print("   ✅ Firestore write successful")
    
    # Test read
    doc = test_ref.get()
    if doc.exists:
        print("   ✅ Firestore read successful")
        test_ref.delete()
        print("   ✅ Firestore delete successful")
    
    # Test Storage
    bucket = storage.bucket()
    print(f"   ✅ Storage bucket accessible: {bucket.name}")
    
except Exception as e:
    error_msg = str(e)
    if "SERVICE_DISABLED" in error_msg or "API has not been used" in error_msg:
        print(f"   ❌ Service disabled - Enable Firestore API:")
        print(f"      https://console.cloud.google.com/apis/library/firestore.googleapis.com?project={PROJECT_ID}")
    else:
        print(f"   ❌ Error: {error_msg}")

# Test 2: Vertex AI Embeddings
print("\n2️⃣ Testing Vertex AI Embeddings...")
try:
    try:
        from langchain_google_vertexai import VertexAIEmbeddings
    except ImportError:
        from langchain_community.embeddings import VertexAIEmbeddings
    
    embeddings = VertexAIEmbeddings(
        model_name="text-embedding-004",
        project=PROJECT_ID,
        location="us-central1"
    )
    
    # Test embedding
    test_text = "This is a test"
    result = embeddings.embed_query(test_text)
    print(f"   ✅ Embedding generated: {len(result)} dimensions")
    
except ImportError:
    print("   ⚠️  langchain-community not installed")
    print("      Install: pip install langchain-community langchain-google-vertexai")
except Exception as e:
    error_msg = str(e)
    if "PERMISSION_DENIED" in error_msg:
        print(f"   ❌ Permission denied - Grant aiplatform.user role:")
        print(f"      gcloud projects add-iam-policy-binding {PROJECT_ID} \\")
        print(f"        --member='serviceAccount:{SA_EMAIL}' \\")
        print(f"        --role='roles/aiplatform.user'")
    elif "API" in error_msg and "not enabled" in error_msg:
        print(f"   ❌ API not enabled - Enable Vertex AI API:")
        print(f"      https://console.cloud.google.com/apis/library/aiplatform.googleapis.com?project={PROJECT_ID}")
    else:
        print(f"   ❌ Error: {error_msg}")

# Test 3: Gemini (Vertex AI)
print("\n3️⃣ Testing Gemini (Vertex AI)...")
try:
    import vertexai
    from vertexai.generative_models import GenerativeModel
    
    vertexai.init(project=PROJECT_ID, location="us-central1")
    
    # Try multiple model names
    model_names = ["gemini-1.5-flash", "gemini-1.5-pro", "gemini-pro"]
    model = None
    for model_name in model_names:
        try:
            model = GenerativeModel(model_name)
            print(f"   Using model: {model_name}")
            break
        except:
            continue
    
    if not model:
        raise Exception("Could not initialize any Gemini model")
    
    response = model.generate_content("Say 'Hello' in one word.")
    print(f"   ✅ Gemini connection successful")
    print(f"   ✅ Response: {response.text.strip()}")
    
except ImportError:
    print("   ⚠️  google-cloud-aiplatform not installed")
    print("      Install: pip install google-cloud-aiplatform")
except Exception as e:
    error_msg = str(e)
    if "PERMISSION_DENIED" in error_msg:
        print(f"   ❌ Permission denied - Grant aiplatform.user role")
    elif "API" in error_msg and "not enabled" in error_msg:
        print(f"   ❌ API not enabled - Enable Vertex AI API")
    else:
        print(f"   ❌ Error: {error_msg}")

# Test 4: Cloud Storage
print("\n4️⃣ Testing Cloud Storage...")
try:
    from google.cloud import storage
    
    client = storage.Client(project=PROJECT_ID)
    
    # List buckets
    buckets = list(client.list_buckets())
    print(f"   ✅ Storage client working")
    print(f"   ✅ Found {len(buckets)} bucket(s)")
    
    # Test bucket access
    bucket_name = f"{PROJECT_ID}.appspot.com"
    try:
        bucket = client.bucket(bucket_name)
        if bucket.exists():
            print(f"   ✅ Default bucket accessible: {bucket_name}")
        else:
            print(f"   ⚠️  Default bucket does not exist: {bucket_name}")
    except Exception as e:
        print(f"   ⚠️  Bucket check: {e}")
    
except Exception as e:
    error_msg = str(e)
    print(f"   ❌ Error: {error_msg}")

# Summary
print("\n" + "=" * 60)
print("📋 Summary")
print("=" * 60)
print("\nTo enable APIs manually:")
print(f"   1. Visit: https://console.cloud.google.com/apis/library?project={PROJECT_ID}")
print("   2. Enable:")
print("      - Vertex AI API (aiplatform.googleapis.com)")
print("      - Cloud Firestore API (firestore.googleapis.com)")
print("      - Cloud Storage API (storage-api.googleapis.com)")
print("\nTo grant permissions:")
print(f"   gcloud projects add-iam-policy-binding {PROJECT_ID} \\")
print(f"     --member='serviceAccount:{SA_EMAIL}' \\")
print(f"     --role='roles/aiplatform.user'")
