# Enable All GCP Services - Manual Steps

Your project `srs-creator` needs billing enabled and APIs activated.

## Step 1: Enable Billing (Required)

1. Go to: https://console.cloud.google.com/billing?project=srs-creator
2. Link a billing account (use your $300 free credit account)
3. Wait a few minutes for billing to activate

## Step 2: Enable APIs

Visit: https://console.cloud.google.com/apis/library?project=srs-creator

Enable these APIs:

### Required APIs
- ✅ **Vertex AI API** (`aiplatform.googleapis.com`) - For embeddings and Gemini
- ✅ **Cloud Firestore API** (`firestore.googleapis.com`) - Database
- ✅ **Cloud Storage API** (`storage-api.googleapis.com`) - File storage
- ✅ **Firebase Storage API** (`firebasestorage.googleapis.com`) - Firebase storage

Click each API and click "Enable"

## Step 3: Grant Service Account Permissions

Go to: https://console.cloud.google.com/iam-admin/iam?project=srs-creator

Find: `firebase-adminsdk-fbsvc@srs-creator.iam.gserviceaccount.com`

Click "Edit" and add these roles:
- ✅ **Vertex AI User** (`roles/aiplatform.user`) - For Vertex AI
- ✅ **Cloud Datastore User** (`roles/datastore.user`) - For Firestore
- ✅ **Storage Admin** (`roles/storage.admin`) - For Storage

Or via CLI:
```bash
SA_EMAIL="firebase-adminsdk-fbsvc@srs-creator.iam.gserviceaccount.com"
PROJECT="srs-creator"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/aiplatform.user"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/datastore.user"

gcloud projects add-iam-policy-binding $PROJECT \
  --member="serviceAccount:$SA_EMAIL" \
  --role="roles/storage.admin"
```

## Step 4: Verify Everything Works

Run:
```bash
python scripts/verify_services.py
```

All tests should show ✅

## Quick Links

- **APIs Dashboard**: https://console.cloud.google.com/apis/library?project=srs-creator
- **IAM Permissions**: https://console.cloud.google.com/iam-admin/iam?project=srs-creator
- **Billing**: https://console.cloud.google.com/billing?project=srs-creator
- **Vertex AI Console**: https://console.cloud.google.com/vertex-ai?project=srs-creator
- **Firestore Console**: https://console.cloud.google.com/firestore?project=srs-creator

