# Setup Guide

## Prerequisites

- Python 3.9+
- Node.js 16+
- GCP account with Vertex AI enabled
- Firebase credentials file in parent directory

## Step 1: Credentials

Credentials should be in parent directory:
- `../firebase-credentials_dev.json` - Development (default)
- `../firebase-credentials_prod.json` - Production

The app automatically uses dev credentials for development.

## Step 2: Enable GCP Services

**IMPORTANT**: Enable billing first, then APIs.

### 2a. Enable Billing (Required)
1. Go to: https://console.cloud.google.com/billing/enable?project=srs-creator
2. Link your billing account ($300 free credits)
3. Wait 2-3 minutes

### 2b. Enable APIs
Visit: https://console.cloud.google.com/apis/library?project=srs-creator

Enable:
- Vertex AI API (`aiplatform.googleapis.com`)
- Cloud Firestore API (`firestore.googleapis.com`)
- Cloud Storage API (`storage-api.googleapis.com`)

### 2c. Grant Permissions
Go to: https://console.cloud.google.com/iam-admin/iam?project=srs-creator

Find: `firebase-adminsdk-fbsvc@srs-creator.iam.gserviceaccount.com`

Add roles:
- `Vertex AI User` (roles/aiplatform.user)
- `Cloud Datastore User` (roles/datastore.user)
- `Storage Admin` (roles/storage.admin)

### Verify
```bash
python scripts/verify_services.py
```

See `SERVICES_STATUS.md` for detailed status and links.

## Step 3: Backend Setup

```bash
cd backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment (uses dev credentials by default)
cp ../configs/secrets.env .env
# Edit PROJECT_ID in .env to match your dev project (srs-creator)

# Test Gemini connection
python ../scripts/test_gemini.py

# Start server
python run_server.py
```

Backend runs at http://localhost:8000

## Step 4: Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Configure (optional - defaults work for local dev)
echo "REACT_APP_API_URL=http://localhost:8000" > .env.local

# Start server
npm start
```

Frontend runs at http://localhost:3000

## Step 5: Start the Application

**Terminal 1 - Backend:**
```bash
cd backend
source venv/bin/activate
python run_server.py
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm start
```

Opens at http://localhost:3000

## Step 6: Test

1. Open http://localhost:3000
2. Upload a test file (PDF/TXT/MD/DOCX)
3. Ask a question in the chatbot
4. Verify Gemini responses with source references

## Switching Environments

To switch between dev and prod:

1. **Development (default)**:
   - Uses `../firebase-credentials_dev.json`
   - Project: `srs-creator`
   - Set in `backend/.env`: `PROJECT_ID=srs-creator`

2. **Production**:
   - Uses `../firebase-credentials_prod.json`
   - Project: `srs-creator-app`
   - Set in `backend/.env`: `PROJECT_ID=srs-creator-app`
   - Set `FIREBASE_CREDENTIALS_PATH=../firebase-credentials_prod.json`

## Troubleshooting

### "Permission Denied"
Grant Vertex AI permissions:
```bash
gcloud projects add-iam-policy-binding srs-creator \
  --member="serviceAccount:firebase-adminsdk-xxxx@srs-creator.iam.gserviceaccount.com" \
  --role="roles/aiplatform.user"
```

### "API Not Enabled"
```bash
gcloud services enable aiplatform.googleapis.com --project=srs-creator
```

### "Credentials Not Found"
Check file exists:
```bash
ls ../firebase-credentials_dev.json
```

### "Module not found: vertexai"
```bash
cd backend
source venv/bin/activate
pip install google-cloud-aiplatform
```
