#!/usr/bin/env bash
set -euo pipefail

# Requires: gsutil, FIREBASE_CREDENTIALS_PATH exported or default path

BUCKET="srs-creator-kb"

echo "==> Purging Cloud Storage bucket paths (non-destructive bucket)"
gsutil -m rm -r "gs://${BUCKET}/projects/**" || true

echo "==> Purging Firestore 'projects' hierarchy"
export FIREBASE_CREDENTIALS_PATH="${FIREBASE_CREDENTIALS_PATH:-/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json}"
python3 scripts/clear_firestore.py

echo "==> Clearing Pinecone index"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
cd "${PROJECT_ROOT}/backend" && source venv/bin/activate && python3 << PYEOF
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load from project root
secrets_path = Path("${PROJECT_ROOT}") / "configs" / "secrets.env"
if secrets_path.exists():
    load_dotenv(secrets_path)
else:
    print(f"   ⚠️  secrets.env not found at {secrets_path}")

from pinecone import Pinecone

api_key = os.getenv("PINECONE_API_KEY")
index_name = os.getenv("PINECONE_INDEX_NAME", "srs-kb-index")

if api_key:
    pc = Pinecone(api_key=api_key)
    index = pc.Index(index_name)
    
    try:
        stats = index.describe_index_stats()
        print(f"   Current vectors: {stats.total_vector_count}")
        if stats.total_vector_count > 0:
            index.delete(delete_all=True)
            print("   ✅ Cleared all vectors from Pinecone")
        else:
            print("   ✅ Pinecone index is already empty")
    except Exception as e:
        print(f"   ⚠️  Error clearing Pinecone: {e}")
else:
    print("   ⚠️  PINECONE_API_KEY not found")
PYEOF

echo "==> Clear complete"


