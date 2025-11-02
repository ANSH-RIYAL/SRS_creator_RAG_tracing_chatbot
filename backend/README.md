# SRS Creator RAG Chatbot Backend

FastAPI backend for the RAG-powered chatbot with evidence traceability.

## 🏗️ Architecture

- **FastAPI**: REST API framework
- **Firebase**: Firestore + Cloud Storage
- **Vertex AI**: Embeddings + Vector Search
- **DeepSeek/Gemini/OpenAI**: LLM providers

## 🚀 Setup

### Prerequisites

- Python 3.9+
- Firebase credentials file
- GCP project with Vertex AI enabled

### Installation

```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Configuration

Create `.env` file in the `backend/` directory:

```bash
# Copy template
cp ../configs/secrets.env .env

# Edit with your credentials
nano .env
```

### Run Locally

```bash
# Start development server
uvicorn app.main:app --reload --port 8000

# Or use the run script
python run_server.py
```

## 📡 API Endpoints

### Health Check
```http
GET /health
```

### Upload KB
```http
POST /chatbot/upload-kb
Content-Type: multipart/form-data

file: <file>
project_id: string
```

### Query Chatbot
```http
POST /chatbot/query
Content-Type: application/json

{
  "query": "What is the project budget?",
  "project_id": "xxx",
  "session_id": "yyy"
}
```

## 🧪 Testing

```bash
# Install test dependencies
pip install pytest pytest-asyncio httpx

# Run tests
pytest tests/
```

## 🚢 Deployment

### Build Docker Image

```bash
docker build -t srs-rag-chatbot .
```

### Deploy to Cloud Run

```bash
# Build and deploy
gcloud builds submit --config cloudbuild.yaml

# Or manually
gcloud run deploy srs-rag-chatbot \
  --source . \
  --region us-central1 \
  --allow-unauthenticated
```

## 📁 Project Structure

```
backend/
├── app/
│   ├── api/            # API routes
│   │   └── routers/    # Route handlers
│   ├── core/           # Configuration
│   ├── models/         # Schemas
│   └── services/       # Business logic
│       ├── firebase_client.py
│       ├── vertex_ai_client.py
│       ├── llm_service.py
│       └── rag_service.py
├── requirements.txt
├── Dockerfile
└── cloudbuild.yaml
```

## 🔧 Services

### Firebase Client
Handles Firestore and Storage operations.

### Vertex AI Client
Manages embeddings and vector search operations.

### LLM Service
Generates responses using DeepSeek, Gemini, or OpenAI.

### RAG Service
Orchestrates the complete RAG workflow.

## 🔐 Environment Variables

See `configs/secrets.env` for all configuration options.

## 📝 Notes

- Ensure `firebase-credentials.json` is in the root directory
- Vertex AI Vector Search index must be created before use
- All LLM API keys must be valid

