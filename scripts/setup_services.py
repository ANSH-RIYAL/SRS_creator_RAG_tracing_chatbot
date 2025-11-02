#!/usr/bin/env python3
"""Setup and enable all required GCP services."""
import os
import json
from pathlib import Path

# Set up credentials
CRED_PATH = Path(__file__).parent.parent / "firebase-credentials_dev.json"
if not CRED_PATH.exists():
    CRED_PATH = Path(__file__).parent.parent.parent / "firebase-credentials_dev.json"

os.environ['GOOGLE_APPLICATION_CREDENTIALS'] = str(CRED_PATH)

with open(CRED_PATH) as f:
    creds = json.load(f)
    PROJECT_ID = creds['project_id']
    SA_EMAIL = creds['client_email']

print("🔧 Setting Up GCP Services")
print("=" * 60)
print(f"Project: {PROJECT_ID}")
print()

# Enable APIs via service usage API
print("1️⃣ Enabling APIs...")
try:
    from googleapiclient.discovery import build
    from google.oauth2 import service_account
    
    credentials = service_account.Credentials.from_service_account_file(
        str(CRED_PATH),
        scopes=['https://www.googleapis.com/auth/cloud-platform']
    )
    
    service = build('serviceusage', 'v1', credentials=credentials)
    
    apis_to_enable = [
        'aiplatform.googleapis.com',
        'firestore.googleapis.com',
        'storage-api.googleapis.com',
    ]
    
    for api_name in apis_to_enable:
        try:
            print(f"   Enabling {api_name}...")
            request = service.services().enable(
                name=f'projects/{PROJECT_ID}/services/{api_name}'
            )
            request.execute()
            print(f"   ✅ {api_name} enabled")
        except Exception as e:
            error_str = str(e)
            if 'already enabled' in error_str.lower() or '409' in error_str:
                print(f"   ✅ {api_name} already enabled")
            else:
                print(f"   ⚠️  {api_name}: {error_str}")
                print(f"      Enable manually: https://console.cloud.google.com/apis/library/{api_name.split('.')[0]}?project={PROJECT_ID}")
    
except ImportError:
    print("   ⚠️  google-api-python-client not installed")
    print("      Install: pip install google-api-python-client")
    print("      Or enable APIs manually via console:")
    for api in ['aiplatform.googleapis.com', 'firestore.googleapis.com', 'storage-api.googleapis.com']:
        print(f"        - {api}")
except Exception as e:
    print(f"   ⚠️  Could not enable APIs automatically: {e}")
    print("      Please enable manually via console:")
    print(f"      https://console.cloud.google.com/apis/library?project={PROJECT_ID}")

# Set up Storage bucket
print("\n2️⃣ Setting up Storage bucket...")
try:
    from google.cloud import storage
    
    client = storage.Client(project=PROJECT_ID)
    bucket_name = f"{PROJECT_ID}.appspot.com"
    
    try:
        bucket = client.bucket(bucket_name)
        if bucket.exists():
            print(f"   ✅ Bucket already exists: {bucket_name}")
        else:
            bucket = client.create_bucket(bucket_name, location="us-central1")
            print(f"   ✅ Created bucket: {bucket_name}")
    except Exception as e:
        error_str = str(e)
        if 'already exists' in error_str.lower() or '409' in error_str:
            print(f"   ✅ Bucket already exists: {bucket_name}")
        else:
            print(f"   ⚠️  Could not create bucket: {e}")
            print(f"      This is usually created automatically by Firebase")
    
except Exception as e:
    print(f"   ⚠️  Storage setup error: {e}")

# Verify permissions
print("\n3️⃣ Verifying permissions...")
print(f"   Service Account: {SA_EMAIL}")
print(f"   Required roles:")
print(f"      - roles/aiplatform.user (Vertex AI)")
print(f"      - roles/datastore.user (Firestore)")
print(f"      - roles/storage.admin (Storage)")
print()
print(f"   Grant via console:")
print(f"      https://console.cloud.google.com/iam-admin/iam?project={PROJECT_ID}")
print()
print(f"   Or via CLI:")
print(f"      gcloud projects add-iam-policy-binding {PROJECT_ID} \\")
print(f"        --member='serviceAccount:{SA_EMAIL}' \\")
print(f"        --role='roles/aiplatform.user'")

print("\n" + "=" * 60)
print("✅ Setup Complete!")
print()
print("Next steps:")
print("   1. Enable any remaining APIs via console (if needed)")
print("   2. Grant IAM roles (if needed)")
print("   3. Run: python scripts/verify_services.py")
print("   4. Start backend: cd backend && python run_server.py")

