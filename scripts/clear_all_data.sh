#!/usr/bin/env bash
set -euo pipefail

# Requires: gsutil, FIREBASE_CREDENTIALS_PATH exported or default path

BUCKET="srs-creator-kb"

echo "==> Purging Cloud Storage bucket paths (non-destructive bucket)"
gsutil -m rm -r "gs://${BUCKET}/projects/**" || true

echo "==> Purging Firestore 'projects' hierarchy"
export FIREBASE_CREDENTIALS_PATH="${FIREBASE_CREDENTIALS_PATH:-/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json}"
python3 scripts/clear_firestore.py

echo "==> Clear complete"


