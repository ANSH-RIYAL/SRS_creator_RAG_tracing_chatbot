"""Firebase client for Firestore and Storage operations."""
import os
import firebase_admin
from firebase_admin import credentials, firestore, storage
from typing import Optional
import logging

from app.core.config import settings

logger = logging.getLogger(__name__)

# Initialize Firebase Admin SDK
_initialized = False


def initialize_firebase():
    """Initialize Firebase Admin SDK."""
    global _initialized
    
    if _initialized:
        return
    
    try:
        # Check if Firebase is already initialized
        if firebase_admin._apps:
            logger.info("Firebase already initialized")
            return
        
        # Initialize with credentials
        cred_path = settings.FIREBASE_CREDENTIALS_PATH
        
        # Try to load credentials from path
        if os.path.exists(cred_path):
            cred = credentials.Certificate(cred_path)
            firebase_admin.initialize_app(cred, {
                'storageBucket': settings.FIREBASE_STORAGE_BUCKET
            })
            logger.info(f"✅ Firebase initialized from: {cred_path}")
            _initialized = True
        else:
            # Try common relative fallbacks
            candidates = [
                os.path.join(os.path.dirname(__file__), "..", "..", "..", "firebase-credentials_dev.json"),
                os.path.join(os.path.dirname(__file__), "..", "..", "..", "firebase-credentials_prod.json"),
            ]
            for alt in candidates:
                alt = os.path.abspath(alt)
                if os.path.exists(alt):
                    cred = credentials.Certificate(alt)
                    firebase_admin.initialize_app(cred, {
                        'storageBucket': settings.FIREBASE_STORAGE_BUCKET
                    })
                    logger.info(f"✅ Firebase initialized from: {alt}")
                    _initialized = True
                    break
            if not _initialized:
                raise FileNotFoundError(f"Firebase credentials not found. Tried: {cred_path} and fallbacks {candidates}")
    
    except Exception as e:
        logger.error(f"Failed to initialize Firebase: {e}")
        raise


def get_firestore_client():
    """Get Firestore database client."""
    if not _initialized:
        initialize_firebase()
    return firestore.client()


def get_storage_bucket():
    """Get Firebase Storage bucket."""
    if not _initialized:
        initialize_firebase()
    return storage.bucket()


def save_kb_metadata(project_id: str, kb_item_id: str, metadata: dict):
    """Save KB item metadata to Firestore."""
    db = get_firestore_client()
    doc_ref = db.collection(f"projects/{project_id}/kb_items").document(kb_item_id)
    doc_ref.set(metadata)
    logger.info(f"Saved KB metadata: {kb_item_id}")


def get_kb_metadata(project_id: str, kb_item_id: str) -> Optional[dict]:
    """Get KB item metadata from Firestore."""
    db = get_firestore_client()
    doc_ref = db.collection(f"projects/{project_id}/kb_items").document(kb_item_id)
    doc = doc_ref.get()
    return doc.to_dict() if doc.exists else None


def save_chat_message(project_id: str, session_id: str, message: dict):
    """Save chat message to Firestore."""
    db = get_firestore_client()
    doc_ref = db.collection(f"projects/{project_id}/chat_sessions/{session_id}/messages")
    doc_ref.add(message)
    logger.info(f"Saved chat message for session: {session_id}")


def ensure_default_project(user_id: str) -> dict:
    """Ensure a default project exists for a given user; create if missing.
    Returns the project document data with project_id.
    """
    db = get_firestore_client()
    # Define deterministic default project_id per user
    project_id = f"default-{user_id}"
    doc_ref = db.collection('projects').document(project_id)
    doc = doc_ref.get()
    if not doc.exists:
        doc_ref.set({
            'user_id': user_id,
            'project_name': f"Default Project ({user_id})",
            'created_at': firestore.SERVER_TIMESTAMP
        })
        logger.info(f"Created default project: {project_id}")
    else:
        logger.info(f"Default project already exists: {project_id}")
    return {'project_id': project_id}


def upload_file_to_storage(file_path: str, content: bytes, content_type: str) -> str:
    """Upload file to Firebase Storage and return public URL."""
    bucket = get_storage_bucket()
    blob = bucket.blob(file_path)
    blob.upload_from_string(content, content_type=content_type)
    # Make publicly readable
    blob.make_public()
    url = blob.public_url
    logger.info(f"Uploaded file to Storage: {file_path}")
    return url


def download_file_from_storage(blob_path: str) -> bytes:
    """Download file from Firebase Storage."""
    bucket = get_storage_bucket()
    blob = bucket.blob(blob_path)
    return blob.download_as_bytes()


def save_embeddings_backup(project_id: str, kb_item_id: str, embeddings: list):
    """Save embeddings JSON as backup in Firebase Storage."""
    import json
    content = json.dumps(embeddings, indent=2).encode('utf-8')
    path = f"projects/{project_id}/embeddings/{kb_item_id}.json"
    return upload_file_to_storage(path, content, "application/json")


def get_embeddings_backup(project_id: str, kb_item_id: str) -> list:
    """Retrieve embeddings backup from Firebase Storage."""
    path = f"projects/{project_id}/embeddings/{kb_item_id}.json"
    content = download_file_from_storage(path)
    import json
    return json.loads(content)
