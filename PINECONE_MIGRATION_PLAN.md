# Pinecone Migration Plan & Project Structure Analysis

## 🎯 Migration Goal
Switch from **Vertex AI Vector Search** → **Pinecone** for vector storage/retrieval  
Keep **Vertex AI Embeddings** (`text-embedding-004`) for generating embeddings

---

## 📁 **COMPLETE PROJECT STRUCTURE ANALYSIS**

### **Root Directory**
```
SRS_creator_RAG_tracing_chatbot/
├── configs/                    # Configuration files
├── backend/                    # FastAPI backend
├── frontend/                   # React frontend
├── scripts/                    # Utility scripts
├── test_files/                 # Test documents
└── Documentation files         # Various .md files
```

---

## 🔧 **CONFIGURATION FILES**

### **`configs/secrets.env`**
**Purpose:** Centralized environment variables for all services  
**Status:** ✅ **UPDATED** with Pinecone API key  
**Contains:**
- GCP/Firebase config (PROJECT_ID, credentials paths, storage bucket)
- Vertex AI config (for embeddings only now)
- **NEW:** Pinecone config (API key, environment, index name)
- LLM API keys (optional)

**Migration Impact:** ✅ Already updated with Pinecone key

---

## 🐍 **BACKEND STRUCTURE** (`backend/`)

### **Core Application Files**

#### **`backend/app/main.py`**
**Purpose:** FastAPI application entry point  
**Key Responsibilities:**
- Initialize FastAPI app with CORS
- Register routers (`health`, `chatbot`)
- Initialize Firebase on startup
- Seed default projects for test users

**Migration Impact:** ⚠️ **NO CHANGES NEEDED** - Independent of vector store

---

#### **`backend/app/core/config.py`**
**Purpose:** Pydantic settings for environment variable loading  
**Current Fields:**
- GCP/Vertex AI config
- Firebase config
- LLM API keys
- Embedding config (chunk size, dimensions, etc.)

**Migration Changes Required:**
```python
# ADD THESE FIELDS:
PINECONE_API_KEY: str = Field(alias="PINECONE_API_KEY")
PINECONE_ENVIRONMENT: str = Field(default="us-east-1", alias="PINECONE_ENVIRONMENT")
PINECONE_INDEX_NAME: str = Field(default="srs-kb-index", alias="PINECONE_INDEX_NAME")

# KEEP THESE (for embeddings):
VERTEX_EMBED_MODEL: str = Field(default="text-embedding-004", alias="VERTEX_EMBED_MODEL")
VERTEX_LOCATION: str = Field(default="us-central1", alias="VERTEX_LOCATION")
PROJECT_ID: str = Field(default="srs-creator", alias="PROJECT_ID")

# CAN REMOVE/DEPRECATE (not needed with Pinecone):
# VERTEX_INDEX_ID
# VERTEX_INDEX_RESOURCE_NAME
# VERTEX_INDEX_ENDPOINT_RESOURCE_NAME
```

---

### **API Routers** (`backend/app/api/routers/`)

#### **`backend/app/api/routers/chatbot.py`**
**Purpose:** FastAPI endpoints for chatbot operations  
**Endpoints:**
- `POST /chatbot/upload-kb` - Upload KB file
- `POST /chatbot/query` - Query chatbot

**Migration Impact:** ⚠️ **NO CHANGES NEEDED** - Uses RAG service abstraction

**Key Code:**
```python
from app.services.rag_service import get_rag_service
rag_service = get_rag_service()  # Abstraction layer - no direct vector store calls
```

---

#### **`backend/app/api/routers/health.py`**
**Purpose:** Health check endpoint  
**Migration Impact:** ✅ **NO CHANGES** - Independent

---

### **Service Layer** (`backend/app/services/`)

#### **`backend/app/services/vertex_ai_client.py`** ⚠️ **MAJOR CHANGES**
**Current Purpose:** Handles BOTH embeddings AND vector search  
**Size:** ~337 lines

**Current Methods:**
```python
class VertexAIClient:
    # KEEP THESE (still need for embeddings):
    - create_embeddings(texts: List[str]) → List[List[float]]
    - create_query_embedding(query: str) → List[float]
    
    # REPLACE THESE (move to Pinecone):
    - insert_vectors(vectors, metadata) → None  # Currently uses Vertex AI Vector Search
    - search_vectors(query_vector, top_k, filter_expression) → List[Dict]  # Currently uses MatchService
    
    # DEPRECATE THESE (not needed):
    - _resolve_index_name()
    - _resolve_endpoint_and_deployed()
    - get_index()
    - get_index_endpoint()
```

**Migration Strategy:**
1. **Rename class** to `VertexAIEmbeddingClient` (or split into separate classes)
2. **Keep only embedding methods** (`create_embeddings`, `create_query_embedding`)
3. **Remove all vector search code** (MatchService, IndexService, etc.)
4. **Remove index/endpoint resolution code**

**New Structure:**
```python
class VertexAIEmbeddingClient:
    """Client for Vertex AI Embeddings ONLY."""
    
    def __init__(self):
        self.project_id = settings.PROJECT_ID
        self.location = settings.VERTEX_LOCATION
        self.embed_model = settings.VERTEX_EMBED_MODEL
        # Initialize Vertex AI for embeddings only
    
    def create_embeddings(self, texts: List[str]) -> List[List[float]]:
        # Keep existing implementation
        
    def create_query_embedding(self, query: str) -> List[float]:
        # Keep existing implementation
```

---

#### **`backend/app/services/pinecone_client.py`** ✨ **NEW FILE TO CREATE**
**Purpose:** Pinecone vector store operations  
**Location:** `backend/app/services/pinecone_client.py`

**Required Methods:**
```python
class PineconeClient:
    """Client for Pinecone vector store operations."""
    
    def __init__(self):
        self.api_key = settings.PINECONE_API_KEY
        self.environment = settings.PINECONE_ENVIRONMENT
        self.index_name = settings.PINECONE_INDEX_NAME
        self.dimension = settings.EMBEDDING_DIMENSION  # 768
        # Initialize Pinecone client
        
    def upsert_vectors(
        self, 
        vectors: List[List[float]], 
        metadata: List[Dict[str, Any]]
    ) -> None:
        """
        Upsert vectors to Pinecone index.
        
        Args:
            vectors: List of embedding vectors (768-dim each)
            metadata: List of metadata dicts with:
                - chunk_id
                - kb_item_id
                - user_id
                - project_id
                - chunk_index
                - source_file
                - embedding_model
        """
        # Pinecone upsert format:
        # vectors = [(id, embedding, metadata), ...]
        # Use chunk_id as the vector ID
        
    def search_vectors(
        self,
        query_vector: List[float],
        top_k: int = 5,
        filter_expression: Optional[str] = None  # e.g., "user_id = 'user_001' AND project_id = 'default-user_001'"
    ) -> List[Dict[str, Any]]:
        """
        Search Pinecone index for similar vectors.
        
        Args:
            query_vector: Query embedding (768-dim)
            top_k: Number of results
            filter_expression: Metadata filter (e.g., "user_id = 'x' AND project_id = 'y'")
            
        Returns:
            List of dicts with:
                - metadata (chunk_id, kb_item_id, user_id, project_id, etc.)
                - score (similarity score)
        """
        # Pinecone query format:
        # Use metadata filter for user_id/project_id isolation
        # Return results with metadata and scores
```

**Pinecone Metadata Filtering:**
```python
# Pinecone supports metadata filtering natively:
filter_dict = {
    "user_id": "user_001",
    "project_id": "default-user_001"
}
```

**Implementation Notes:**
- Vector ID = `chunk_id` (unique identifier)
- Metadata includes all filtering fields (`user_id`, `project_id`, `kb_item_id`, etc.)
- Use Pinecone's native metadata filtering (much better than client-side)
- Pinecone returns scores automatically (cosine similarity)

---

#### **`backend/app/services/rag_service.py`** ⚠️ **MODERATE CHANGES**
**Purpose:** Orchestrates RAG workflow (upload, query, chunking)  
**Size:** ~395 lines  
**Current Dependencies:**
```python
from app.services.vertex_ai_client import get_vertex_client
self.vertex_client = get_vertex_client()  # Used for BOTH embeddings AND vector search
```

**Migration Changes Required:**

**1. Update Imports:**
```python
from app.services.vertex_ai_client import get_vertex_embedding_client  # Renamed
from app.services.pinecone_client import get_pinecone_client  # New

class RAGService:
    def __init__(self):
        self.embedding_client = get_vertex_embedding_client()  # Renamed - embeddings only
        self.vector_store = get_pinecone_client()  # New - Pinecone
        self.llm_service = get_llm_service()
```

**2. Update `upload_kb()` method:**
```python
# STEP 4: Generate embeddings (KEEP - same code)
embeddings = self.embedding_client.create_embeddings(chunk_texts)

# STEP 5: Prepare metadata (KEEP - same structure)
vector_metadata = [...]
# Metadata format stays the same:
# {
#     "chunk_id": "...",
#     "kb_item_id": "...",
#     "user_id": "...",
#     "project_id": "...",
#     "chunk_index": 0,
#     "source_file": "...",
#     "embedding_model": "text-embedding-004"
# }

# STEP 6: Upsert to Pinecone (CHANGE - replace Vertex AI Vector Search)
self.vector_store.upsert_vectors(
    vectors=[item['embedding'] for item in vector_metadata],
    metadata=[item['metadata'] for item in vector_metadata]
)
```

**3. Update `query_chatbot()` method:**
```python
# STEP 1: Embed query (KEEP - same code)
query_embedding = self.embedding_client.create_query_embedding(query)

# STEP 2: Search Pinecone (CHANGE - replace Vertex AI Vector Search)
filter_expression = f'user_id = "{user_id}" AND project_id = "{project_id}"'
search_results = self.vector_store.search_vectors(
    query_embedding,
    top_k=5,
    filter_expression=filter_expression
)
# Pinecone returns results with metadata already parsed, scores included

# STEP 3: Retrieve chunks from Storage (KEEP - same code)
# Uses kb_item_id and chunk_id from search_results metadata
```

**Lines to Change:**
- Line 12: Import change
- Line 23: Client initialization change
- Line 114-118: Vector upsert (replace Vertex AI call)
- Line 203-207: Vector search (replace Vertex AI call)

---

#### **`backend/app/services/firebase_client.py`**
**Purpose:** Firebase Admin SDK operations (Firestore + Storage)  
**Migration Impact:** ✅ **NO CHANGES** - Independent of vector store

**Key Functions:**
- `initialize_firebase()` - Initialize Firebase Admin SDK
- `get_firestore_client()` - Get Firestore client
- `get_storage_client()` - Get Cloud Storage client
- `upload_file_to_storage()` - Upload files to Storage
- `download_file_from_storage()` - Download files from Storage
- `save_kb_metadata()` - Save KB metadata to Firestore
- `save_chat_message()` - Save chat logs to Firestore
- `ensure_default_project()` - Create default projects for users

---

#### **`backend/app/services/llm_service.py`**
**Purpose:** LLM interaction (Gemini, DeepSeek, OpenAI)  
**Migration Impact:** ✅ **NO CHANGES** - Independent of vector store

---

### **Models/Schemas** (`backend/app/models/`)

#### **`backend/app/models/schemas.py`**
**Purpose:** Pydantic models for API request/response validation  
**Migration Impact:** ⚠️ **MINOR CHANGE**

**Change Needed:**
```python
class UploadKBResponse(BaseModel):
    kb_item_id: str
    chunks_created: int
    index_id: str  # ← Change to "vector_store" or "pinecone_index" or just remove
    timestamp: datetime
```

**Rationale:** `index_id` currently refers to Vertex AI index name. With Pinecone, we could:
- Remove it (not needed)
- Change to `vector_store: str = "pinecone"`
- Change to `pinecone_index: str = settings.PINECONE_INDEX_NAME`

---

### **Other Backend Files**

#### **`backend/requirements.txt`**
**Migration Changes Required:**
```python
# ADD:
pinecone-client==3.0.0  # Or latest version

# KEEP (for embeddings):
google-cloud-aiplatform==1.38.0  # Still needed for Vertex AI embeddings

# CAN REMOVE (if not needed elsewhere):
# No removal - google-cloud-aiplatform still needed for embeddings
```

---

#### **`backend/Dockerfile`**
**Migration Impact:** ✅ **NO CHANGES** - Just needs Pinecone package in requirements.txt

---

#### **`backend/cloudbuild.yaml`**
**Migration Impact:** ✅ **NO CHANGES** - Build process unchanged

---

## 📜 **SCRIPTS DIRECTORY** (`scripts/`)

### **Vertex AI Setup Scripts** (To Deprecate/Mark Legacy)

#### **`scripts/create_stream_index.py`**
**Purpose:** Creates Vertex AI STREAM_UPDATE index  
**Migration Impact:** ⚠️ **DEPRECATE** - Not needed with Pinecone  
**Action:** Mark as legacy, or delete

---

#### **`scripts/create_stream_index.sh`**
**Purpose:** Shell script to create Vertex AI index  
**Migration Impact:** ⚠️ **DEPRECATE**  
**Action:** Mark as legacy, or delete

---

#### **`scripts/setup_vertex_ai.sh`**
**Purpose:** Setup script for Vertex AI Vector Search  
**Migration Impact:** ⚠️ **DEPRECATE** (or modify to only set up embeddings)  
**Action:** Mark as legacy, or modify for embeddings-only setup

---

#### **`scripts/create_vector_index.py`**
**Purpose:** Create Vertex AI Vector Search index manually  
**Migration Impact:** ⚠️ **DEPRECATE**  
**Action:** Mark as legacy, or delete

---

### **Pinecone Setup Script** (To Create)

#### **`scripts/setup_pinecone_index.py`** ✨ **NEW FILE TO CREATE**
**Purpose:** Create Pinecone index if it doesn't exist  
**Location:** `scripts/setup_pinecone_index.py`

**Implementation:**
```python
"""
Setup script to create Pinecone index for RAG system.
Run this once to initialize the Pinecone index.
"""
from pinecone import Pinecone, ServerlessSpec
from app.core.config import settings

def create_pinecone_index():
    """Create Pinecone index if it doesn't exist."""
    pc = Pinecone(api_key=settings.PINECONE_API_KEY)
    
    # Check if index exists
    existing_indexes = [idx.name for idx in pc.list_indexes()]
    
    if settings.PINECONE_INDEX_NAME in existing_indexes:
        print(f"✅ Index '{settings.PINECONE_INDEX_NAME}' already exists")
        return
    
    # Create index
    print(f"🔧 Creating Pinecone index: {settings.PINECONE_INDEX_NAME}")
    pc.create_index(
        name=settings.PINECONE_INDEX_NAME,
        dimension=settings.EMBEDDING_DIMENSION,  # 768
        metric="cosine",  # or "dotproduct" - matches Vertex AI DOT_PRODUCT
        spec=ServerlessSpec(
            cloud="aws",  # or "gcp" if available
            region=settings.PINECONE_ENVIRONMENT  # e.g., "us-east-1"
        )
    )
    print(f"✅ Index created successfully")

if __name__ == "__main__":
    create_pinecone_index()
```

---

### **Test Scripts** (To Update)

#### **`scripts/test_all_services_manual.py`**
**Purpose:** Manual testing of all services  
**Migration Changes:**
- ✅ Keep: Firestore, Storage, Embeddings tests
- ⚠️ Replace: Vertex AI Vector Search tests → Pinecone tests
- ✅ Keep: Gemini LLM tests

**New Test Sections:**
```python
# Test 4: Pinecone Vector Store - Upsert
# Test 5: Pinecone Vector Store - Query
```

---

#### **`scripts/test_vector_services.py`**
**Purpose:** Test vector search services  
**Migration Impact:** ⚠️ **REWRITE** - Test Pinecone instead of Vertex AI

**New Name:** `scripts/test_pinecone_services.py`

---

#### **`scripts/verify_services.py`**
**Purpose:** Verify all services are working  
**Migration Changes:**
- Remove Vertex AI Vector Search verification
- Add Pinecone verification

---

### **Other Scripts** (No Changes)

#### **`scripts/clear_all_data.sh`**
**Purpose:** Clear all data from Storage and Firestore  
**Migration Impact:** ⚠️ **ADD** - Clear Pinecone index  
**New Command:**
```bash
# Add Pinecone index clearing:
python3 -c "from pinecone import Pinecone; from app.core.config import settings; pc = Pinecone(api_key=settings.PINECONE_API_KEY); pc.delete_index(settings.PINECONE_INDEX_NAME) if settings.PINECONE_INDEX_NAME in [idx.name for idx in pc.list_indexes()] else None; pc.create_index(...)"
```

---

#### **`scripts/populate_test_data.sh`**
**Purpose:** Upload test files for multiple users  
**Migration Impact:** ✅ **NO CHANGES** - Uses API endpoints

---

#### **`scripts/clear_firestore.py`**
**Purpose:** Clear Firestore data  
**Migration Impact:** ✅ **NO CHANGES**

---

## 📚 **DOCUMENTATION FILES**

### **To Update**

#### **`ARCHITECTURE_FLOW.md`**
**Migration Changes:** Update all references to Vertex AI Vector Search → Pinecone

---

#### **`BACKEND_PROCEDURES_VERIFICATION.md`**
**Migration Changes:** Update procedures to use Pinecone

---

#### **`SERVICE_VERIFICATION_SUMMARY.md`**
**Migration Changes:** Replace Vertex AI Vector Search section with Pinecone

---

#### **`SETUP.md`**
**Migration Changes:** 
- Remove Vertex AI Vector Search setup steps
- Add Pinecone setup steps (API key, index creation)

---

#### **`SETUP_STREAM_INDEX.md`**
**Migration Impact:** ⚠️ **DEPRECATE/DELETE** - Not needed with Pinecone

---

### **To Keep As-Is**

- `README.md` - Update references
- `SERVICES_STATUS.md` - Update status

---

## 🎨 **FRONTEND** (`frontend/`)

**Migration Impact:** ✅ **NO CHANGES** - Frontend doesn't interact with vector store directly

**Files:**
- `frontend/src/components/Chatbot.tsx` - Uses API endpoints
- `frontend/src/components/FileUpload.tsx` - Uses API endpoints
- `frontend/src/services/chatbotService.ts` - API client, no direct vector calls

---

## 📋 **MIGRATION IMPLEMENTATION STEPS**

### **Phase 1: Setup & Configuration**
1. ✅ Add Pinecone API key to `configs/secrets.env` (DONE)
2. Update `backend/app/core/config.py`:
   - Add Pinecone fields (API key, environment, index name)
   - Keep Vertex AI fields for embeddings
   - Mark Vertex AI Vector Search fields as deprecated
3. Update `backend/requirements.txt`:
   - Add `pinecone-client`
4. Create `scripts/setup_pinecone_index.py`

---

### **Phase 2: Create Pinecone Client**
1. Create `backend/app/services/pinecone_client.py`:
   - Implement `PineconeClient` class
   - Methods: `upsert_vectors()`, `search_vectors()`
   - Handle metadata filtering (user_id, project_id)
2. Test Pinecone client manually

---

### **Phase 3: Update Vertex AI Client**
1. Rename `vertex_ai_client.py` → `vertex_ai_embedding_client.py` (or refactor)
2. Remove all vector search code:
   - Remove `insert_vectors()`
   - Remove `search_vectors()`
   - Remove index/endpoint resolution methods
   - Remove MatchService, IndexService code
3. Keep only embedding methods:
   - `create_embeddings()`
   - `create_query_embedding()`
4. Update imports/exports

---

### **Phase 4: Update RAG Service**
1. Update imports in `rag_service.py`:
   - Import `get_vertex_embedding_client()` (renamed)
   - Import `get_pinecone_client()` (new)
2. Update `__init__()`:
   - Initialize `self.embedding_client` (Vertex AI)
   - Initialize `self.vector_store` (Pinecone)
3. Update `upload_kb()`:
   - Keep embedding generation (same code)
   - Replace vector upsert: Vertex AI → Pinecone
4. Update `query_chatbot()`:
   - Keep query embedding (same code)
   - Replace vector search: Vertex AI → Pinecone
   - Update result parsing (Pinecone format may differ slightly)

---

### **Phase 5: Update Schemas & Responses**
1. Update `UploadKBResponse`:
   - Change `index_id` → `vector_store` or remove
2. Test API responses

---

### **Phase 6: Update Scripts**
1. Create `setup_pinecone_index.py`
2. Update `test_all_services_manual.py`:
   - Replace Vertex AI Vector Search tests with Pinecone tests
3. Update `test_vector_services.py` → `test_pinecone_services.py`
4. Update `clear_all_data.sh`:
   - Add Pinecone index clearing
5. Mark legacy scripts as deprecated

---

### **Phase 7: Documentation**
1. Update `ARCHITECTURE_FLOW.md`
2. Update `SETUP.md`
3. Update verification/summary documents
4. Delete/deprecate Vertex AI Vector Search docs

---

### **Phase 8: Testing**
1. Test index creation
2. Test upload flow (embeddings → Pinecone upsert)
3. Test query flow (embedding → Pinecone search)
4. Test data isolation (user_001 vs user_002)
5. Test metadata filtering
6. End-to-end testing

---

## 🔑 **KEY DIFFERENCES: Vertex AI vs Pinecone**

| Feature | Vertex AI Vector Search | Pinecone |
|---------|------------------------|----------|
| **Setup** | Complex (index + endpoint deployment) | Simple (create index via API) |
| **Latency** | Higher (gRPC routing, endpoint) | Lower (direct API) |
| **Metadata Filtering** | Client-side (parse datapoint_id) | Native (metadata filter query) |
| **Vector ID** | Embedded in datapoint_id format | Direct (chunk_id as ID) |
| **Scoring** | Distance returned | Score returned (cosine/dotproduct) |
| **Upsert** | `upsert_datapoints()` (STREAM_UPDATE) | `upsert()` (native) |
| **Query** | `find_neighbors()` via MatchService | `query()` with metadata filter |
| **Cost** | GCP pricing | Free tier available |

---

## ✅ **BENEFITS OF MIGRATION**

1. **Lower Latency** - Direct API calls vs gRPC routing
2. **Simpler Setup** - No index/endpoint deployment
3. **Better Filtering** - Native metadata filtering
4. **Free Tier** - Pinecone free tier for development
5. **Easier Testing** - Simpler API, easier to mock/test

---

## 📝 **IMPLEMENTATION CHECKLIST**

- [ ] Update `config.py` with Pinecone fields
- [ ] Add `pinecone-client` to `requirements.txt`
- [ ] Create `pinecone_client.py`
- [ ] Refactor `vertex_ai_client.py` (remove vector search)
- [ ] Update `rag_service.py` to use Pinecone
- [ ] Update `schemas.py` (UploadKBResponse)
- [ ] Create `setup_pinecone_index.py`
- [ ] Update test scripts
- [ ] Update documentation
- [ ] Test end-to-end
- [ ] Clean up legacy scripts

---

**Next Step:** Review this plan, then proceed with implementation.

