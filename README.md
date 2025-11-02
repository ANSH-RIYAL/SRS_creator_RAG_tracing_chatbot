# SRS Creator RAG Tracing Chatbot

A standalone RAG-powered chatbot with evidence traceability for Knowledge Base content. This serves as the foundation for integration into the main SRS Creator platform.

## Features

- **KB Upload & Embedding**: Upload files (PDF/TXT/MD/DOCX) → Generate embeddings → Index in Vector Search
- **RAG Query**: Question → Vector Search → Context Retrieval → Gemini LLM → Response with Sources
- **Evidence Traceability**: Every response includes chunk-level and document-level references

## Tech Stack

- **Backend**: FastAPI (GCP Cloud Run)
- **Vector Store**: Vertex AI Vector Search
- **Embeddings**: Vertex AI (`textembedding-gecko@001`)
- **LLM**: Gemini Pro (via Vertex AI)
- **Database**: Firestore (metadata, chat history)
- **Storage**: Firebase Cloud Storage (KB files)
- **Frontend**: React + TypeScript

## Quick Start

See [SETUP.md](SETUP.md) for detailed setup instructions.

```bash
# Backend
cd backend
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp ../configs/secrets.env .env
python run_server.py

# Frontend (new terminal)
cd frontend
npm install
npm start
```

Open http://localhost:3000

## Project Structure

```
├── backend/          # FastAPI application
├── frontend/         # React application
├── configs/          # Configuration files
├── scripts/          # Setup and utility scripts
├── README.md         # This file
└── SETUP.md          # Setup instructions
```

## Credentials

The app uses service account credentials for all Google Cloud services:
- **Dev**: `../firebase-credentials_dev.json` (default)
- **Prod**: `../firebase-credentials_prod.json`

One service account works for Firebase, Vertex AI, Gemini, and all GCP services.

## API Endpoints

- `POST /chatbot/upload-kb` - Upload and process KB file
- `POST /chatbot/query` - Query chatbot with RAG
- `GET /health` - Health check

See API docs at http://localhost:8000/docs when backend is running.