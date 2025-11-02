#!/usr/bin/env python3
"""Test Gemini API connection."""
import sys
import os

# Add parent to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))

from app.core.config import settings
from app.services.llm_service import get_llm_service

def test_gemini():
    """Test Gemini API."""
    print("🧪 Testing Gemini Integration")
    print("=" * 50)
    
    # Check credentials
    cred_path = settings.FIREBASE_CREDENTIALS_PATH
    if not os.path.exists(cred_path):
        parent_path = os.path.join(os.path.dirname(os.path.dirname(cred_path)), "firebase-credentials.json")
        if os.path.exists(parent_path):
            print(f"✅ Found credentials: {parent_path}")
        else:
            print(f"❌ Credentials not found at {cred_path} or {parent_path}")
            return False
    else:
        print(f"✅ Found credentials: {cred_path}")
    
    print(f"\n📋 Configuration:")
    print(f"   Project ID: {settings.PROJECT_ID}")
    print(f"   Location: {settings.VERTEX_LOCATION}")
    
    # Test Gemini
    print(f"\n🤖 Testing Gemini...")
    try:
        llm_service = get_llm_service()
        
        test_query = "Say 'Hello, Gemini is working!' in one sentence."
        test_context = "This is a test context."
        
        print(f"   Query: {test_query}")
        response = llm_service.generate_response_gemini(test_query, test_context)
        
        print(f"\n✅ Success!")
        print(f"   Response: {response}")
        return True
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        print(f"\n💡 Troubleshooting:")
        print(f"   1. Enable Vertex AI API:")
        print(f"      gcloud services enable aiplatform.googleapis.com --project={settings.PROJECT_ID}")
        print(f"   2. Grant permissions:")
        print(f"      gcloud projects add-iam-policy-binding {settings.PROJECT_ID} \\")
        print(f"        --member='serviceAccount:YOUR_SERVICE_ACCOUNT@YOUR_PROJECT.iam.gserviceaccount.com' \\")
        print(f"        --role='roles/aiplatform.user'")
        return False

if __name__ == "__main__":
    success = test_gemini()
    sys.exit(0 if success else 1)

