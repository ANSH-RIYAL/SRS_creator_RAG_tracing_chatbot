#!/usr/bin/env python3
"""Test GCP/Firebase connection with dev credentials."""
import sys
import os
import json

# Set credentials
CRED_PATH = "../firebase-credentials_dev.json"
if not os.path.exists(CRED_PATH):
    print(f"❌ Credentials not found: {CRED_PATH}")
    sys.exit(1)

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = os.path.abspath(CRED_PATH)

# Load credentials info
with open(CRED_PATH) as f:
    creds = json.load(f)
    project_id = creds.get('project_id')
    client_email = creds.get('client_email')

print("🧪 Testing GCP/Firebase Connection")
print("=" * 50)
print(f"📋 Project ID: {project_id}")
print(f"📧 Service Account: {client_email}")
print(f"🔑 Credentials: {CRED_PATH}")
print()

# Test Firebase
print("1️⃣ Testing Firebase...")
try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    
    cred = credentials.Certificate(CRED_PATH)
    app = firebase_admin.initialize_app(cred, {
        'projectId': project_id
    })
    
    db = firestore.client()
    print("✅ Firebase/Firestore connection successful")
    
    # Test a simple read
    test_ref = db.collection('_test').limit(1).get()
    print(f"✅ Firestore read test: {len(test_ref)} documents")
    
except Exception as e:
    print(f"❌ Firebase error: {e}")
    sys.exit(1)

# Test Vertex AI
print("\n2️⃣ Testing Vertex AI...")
try:
    from google.cloud import aiplatform
    
    aiplatform.init(project=project_id, location="us-central1")
    print("✅ Vertex AI initialization successful")
    
except ImportError:
    print("⚠️  google-cloud-aiplatform not installed")
    print("   Install: pip install google-cloud-aiplatform")
except Exception as e:
    print(f"⚠️  Vertex AI error: {e}")
    print("   This might be due to:")
    print("   - API not enabled (run: gcloud services enable aiplatform.googleapis.com)")
    print("   - Missing permissions (add roles/aiplatform.user to service account)")

# Test Gemini
print("\n3️⃣ Testing Gemini...")
try:
    import vertexai
    from vertexai.generative_models import GenerativeModel
    
    vertexai.init(project=project_id, location="us-central1")
    model = GenerativeModel("gemini-pro")
    
    response = model.generate_content("Say 'Hello' in one word.")
    print(f"✅ Gemini connection successful")
    print(f"   Response: {response.text.strip()}")
    
except ImportError:
    print("⚠️  Vertex AI SDK not installed")
    print("   Install: pip install google-cloud-aiplatform")
except Exception as e:
    print(f"⚠️  Gemini error: {e}")
    print("   This might be due to:")
    print("   - API not enabled")
    print("   - Missing permissions")

print("\n" + "=" * 50)
print("✅ Connection tests complete")
print("\n📝 Next steps:")
print("   1. Install backend dependencies: cd backend && pip install -r requirements.txt")
print("   2. Start backend: python run_server.py")
print("   3. Start frontend: cd frontend && npm start")

