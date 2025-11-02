#!/usr/bin/env python3
import os
from firebase_admin import firestore, credentials, initialize_app

cred_path = os.environ.get("FIREBASE_CREDENTIALS_PATH") or \
    "/Users/anshriyal/Downloads/github/SRS_creator/firebase-credentials_dev.json"

if not os.path.exists(cred_path):
    raise SystemExit(f"Creds not found: {cred_path}")

initialize_app(credentials.Certificate(cred_path))
db = firestore.client()

def delete_collection(coll_ref, batch_size=500):
    docs = coll_ref.limit(batch_size).stream()
    deleted = 0
    for doc in docs:
        doc.reference.delete()
        deleted += 1
    if deleted >= batch_size:
        return delete_collection(coll_ref, batch_size)

print("Clearing Firestore collections under 'projects'")
projects = db.collection('projects').stream()
for p in projects:
    pid = p.id
    print(f"- Deleting project {pid}")
    # delete nested collections
    for sub in ["kb_items", "chat_sessions", "clarifications", "srs_documents", "events", "summaries"]:
        delete_collection(db.collection(f"projects/{pid}/{sub}"))
    # delete the project doc
    p.reference.delete()

print("Done")


