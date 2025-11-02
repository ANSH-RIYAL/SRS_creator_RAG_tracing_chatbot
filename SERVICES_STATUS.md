# GCP Services Setup Status

## Current Status

**Project**: `srs-creator`  
**Service Account**: `firebase-adminsdk-fbsvc@srs-creator.iam.gserviceaccount.com`

### ✅ What's Working
- ✅ Credentials properly configured
- ✅ Storage client accessible
- ✅ Backend dependencies installed

### ❌ What Needs Setup

#### 1. Enable Billing (REQUIRED FIRST STEP)
**Status**: Billing account disabled  
**Action**: Enable billing to use Vertex AI and other paid services

**Steps**:
1. Go to: https://console.cloud.google.com/billing/enable?project=srs-creator
2. Link your billing account (with $300 free credits)
3. Wait 2-3 minutes for activation

#### 2. Enable APIs
Enable these APIs at: https://console.cloud.google.com/apis/library?project=srs-creator

- **Vertex AI API** (`aiplatform.googleapis.com`) - For embeddings and Gemini
  - Direct link: https://console.cloud.google.com/apis/library/aiplatform.googleapis.com?project=srs-creator
  
- **Cloud Firestore API** (`firestore.googleapis.com`) - Database
  - Direct link: https://console.cloud.google.com/apis/library/firestore.googleapis.com?project=srs-creator
  
- **Cloud Storage API** (`storage-api.googleapis.com`) - File storage
  - Direct link: https://console.cloud.google.com/apis/library/storage-api.googleapis.com?project=srs-creator

For each API: Click "Enable" button

#### 3. Grant Service Account Permissions
Go to: https://console.cloud.google.com/iam-admin/iam?project=srs-creator

Find: `firebase-adminsdk-fbsvc@srs-creator.iam.gserviceaccount.com`

Click "Edit" → Add these roles:
- `Vertex AI User` (`roles/aiplatform.user`)
- `Cloud Datastore User` (`roles/datastore.user`) 
- `Storage Admin` (`roles/storage.admin`)

## Verification

After completing the above steps, run:

```bash
python scripts/verify_services.py
```

All tests should show ✅

## Quick Links

- **Billing**: https://console.cloud.google.com/billing?project=srs-creator
- **APIs Dashboard**: https://console.cloud.google.com/apis/library?project=srs-creator
- **IAM**: https://console.cloud.google.com/iam-admin/iam?project=srs-creator
- **Vertex AI**: https://console.cloud.google.com/vertex-ai?project=srs-creator
- **Firestore**: https://console.cloud.google.com/firestore?project=srs-creator

## Expected After Setup

Once everything is enabled:
- ✅ Firebase Admin → Firestore read/write
- ✅ Vertex AI Embeddings → Generate embeddings
- ✅ Gemini → Generate responses
- ✅ Cloud Storage → Store files
- ✅ Vector Search → (will be set up on first KB upload)

