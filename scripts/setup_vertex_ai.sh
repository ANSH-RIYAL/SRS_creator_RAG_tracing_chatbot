#!/bin/bash

# Setup script for Vertex AI Vector Search
# This script enables APIs and sets up the vector search infrastructure

set -e  # Exit on error

PROJECT_ID="srs-creator-app"
LOCATION="us-central1"
INDEX_ID="srs-kb-index"

echo "🔧 Setting up Vertex AI for project: $PROJECT_ID"

# Step 1: Enable required APIs
echo ""
echo "📡 Enabling required APIs..."
gcloud services enable aiplatform.googleapis.com --project=$PROJECT_ID
gcloud services enable storage-api.googleapis.com --project=$PROJECT_ID
gcloud services enable storage-component.googleapis.com --project=$PROJECT_ID

echo "✅ APIs enabled"

# Step 2: Create a bucket for Vector Search (if needed)
echo ""
echo "🪣 Checking storage bucket..."
BUCKET_NAME="${PROJECT_ID}-vector-search"

if ! gsutil ls -b gs://$BUCKET_NAME 2>/dev/null; then
    echo "Creating storage bucket: $BUCKET_NAME"
    gsutil mb -p $PROJECT_ID -l $LOCATION gs://$BUCKET_NAME
    echo "✅ Bucket created"
else
    echo "✅ Bucket already exists"
fi

# Step 3: Verify service account permissions
echo ""
echo "🔐 Verifying service account permissions..."
SA_EMAIL=$(gcloud iam service-accounts list --project=$PROJECT_ID --filter="displayName:Firebase Admin" --format="value(email)" | head -1)

if [ -z "$SA_EMAIL" ]; then
    echo "⚠️  Could not find Firebase Admin service account automatically"
    echo "   Please add these roles manually:"
    echo "   - roles/aiplatform.user"
    echo "   - roles/storage.admin"
else
    echo "Found service account: $SA_EMAIL"
    
    # Check if roles are assigned
    HAS_AI_ROLE=$(gcloud projects get-iam-policy $PROJECT_ID --flatten="bindings[].members" --filter="bindings.members:$SA_EMAIL AND bindings.role:roles/aiplatform.user" --format="value(bindings.role)" | head -1)
    
    if [ -z "$HAS_AI_ROLE" ]; then
        echo "Adding Vertex AI permissions..."
        gcloud projects add-iam-policy-binding $PROJECT_ID \
            --member="serviceAccount:$SA_EMAIL" \
            --role="roles/aiplatform.user" \
            --condition=None
        echo "✅ Added aiplatform.user role"
    else
        echo "✅ Vertex AI permissions already exist"
    fi
fi

# Step 4: Note about Vector Search Index
echo ""
echo "📝 Next Steps:"
echo ""
echo "The Vector Search index will be created automatically when you:"
echo "1. Start the backend server"
echo "2. Upload your first KB file"
echo ""
echo "Or you can create it manually using:"
echo "  python scripts/create_vector_index.py"
echo ""
echo "✅ Setup complete!"
echo ""
echo "You can now:"
echo "  1. cd backend && python run_server.py"
echo "  2. Upload a KB file via the frontend"
echo "  3. The index will be created automatically"

