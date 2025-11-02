#!/bin/bash
# Enable all required GCP services for the RAG chatbot

set -e

PROJECT_ID="srs-creator"
echo "🔧 Enabling GCP services for project: $PROJECT_ID"
echo ""

# Set credentials path
export GOOGLE_APPLICATION_CREDENTIALS="../firebase-credentials_dev.json"

# Enable required APIs
APIS=(
    "aiplatform.googleapis.com"          # Vertex AI
    "firestore.googleapis.com"            # Firestore
    "firebasestorage.googleapis.com"      # Firebase Storage
    "storage-component.googleapis.com"    # Cloud Storage
    "storage-api.googleapis.com"          # Storage API
)

echo "📡 Enabling APIs..."
for api in "${APIS[@]}"; do
    echo -n "  - $api ... "
    if gcloud services enable "$api" --project="$PROJECT_ID" 2>&1 | grep -q "enabled\|already enabled"; then
        echo "✅"
    else
        echo "⚠️  (may need manual enable or permissions)"
    fi
done

echo ""
echo "✅ API enablement complete"
echo ""
echo "🔐 Setting up permissions..."

# Get service account email from credentials
SA_EMAIL=$(python3 -c "import json; print(json.load(open('../firebase-credentials_dev.json'))['client_email'])" 2>/dev/null || echo "")

if [ -z "$SA_EMAIL" ]; then
    echo "⚠️  Could not read service account email from credentials"
    echo "   Please grant these roles manually:"
    echo "   - roles/aiplatform.user (Vertex AI)"
    echo "   - roles/datastore.user (Firestore)"
    echo "   - roles/storage.admin (Storage)"
else
    echo "Found service account: $SA_EMAIL"
    
    # Grant Vertex AI permissions
    echo -n "  - Granting aiplatform.user ... "
    if gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="serviceAccount:$SA_EMAIL" \
        --role="roles/aiplatform.user" \
        --condition=None 2>&1 | grep -q "Updated IAM policy\|already has"; then
        echo "✅"
    else
        echo "⚠️  (may already have or need manual grant)"
    fi
    
    # Grant Storage permissions
    echo -n "  - Granting storage.admin ... "
    if gcloud projects add-iam-policy-binding "$PROJECT_ID" \
        --member="serviceAccount:$SA_EMAIL" \
        --role="roles/storage.admin" \
        --condition=None 2>&1 | grep -q "Updated IAM policy\|already has"; then
        echo "✅"
    else
        echo "⚠️  (may already have or need manual grant)"
    fi
fi

echo ""
echo "📋 Verification:"
echo "   Check enabled APIs: https://console.cloud.google.com/apis/library?project=$PROJECT_ID"
echo "   Check IAM: https://console.cloud.google.com/iam-admin/iam?project=$PROJECT_ID"

