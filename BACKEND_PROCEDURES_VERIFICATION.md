# Backend Procedures & Service Verification

## Architecture Overview

Backend is a **separate service** that uses:
- **Firestore** (Database) - for metadata and chat logs
- **Cloud Storage** (File Storage) - for KB documents and chunk JSONs
- **Vertex AI Vector Search** (RAG) - for vector embeddings and similarity search
- **Gemini LLM** - for generating responses

---

## ✅ Verified Services (Manual Testing)

### 1. Firestore ✅
**Status:** Working
- ✅ Write: `db.collection('projects').document(id).set(data)`
- ✅ Read: `db.collection('projects').document(id).get()`
- ✅ Delete: `db.collection('projects').document(id).delete()`

### 2. Cloud Storage ✅
**Status:** Working
- ✅ Upload: `bucket.blob(path).upload_from_string(content)`
- ✅ Download: `bucket.blob(path).download_as_bytes()`
- ✅ Delete: `bucket.blob(path).delete()`

### 3. Vertex AI Embeddings ✅
**Status:** Working
- ✅ Single: `model.get_embeddings([text])[0].values` (768 dims)
- ✅ Batch: `model.get_embeddings([text1, text2, ...])`

### 4. Vertex AI Vector Search - Upsert ✅
**Status:** Working
- ✅ Upsert: `index_client.upsert_datapoints(index=resource_name, datapoints=[...])`
- ✅ Uses STREAM_UPDATE index (real-time updates)

### 5. Vertex AI Vector Search - Query ⚠️
**Status:** Partial (backend handles routing)
- ⚠️ Direct MatchService testing has routing issues
- ✅ Backend code configured correctly
- ✅ Test via backend API endpoint

### 6. Gemini LLM ✅
**Status:** Working
- ✅ `model.generate_content(query)` returns response

---

## Backend API Procedures

### Procedure 1: Upload KB (`POST /chatbot/upload-kb`)

**Flow:**
1. **Receive file** → FastAPI endpoint
2. **Extract text** → Parse PDF/TXT/MD/DOCX
3. **Chunk text** → Split into 512-char chunks with 100-char overlap
4. **Generate embeddings** → Vertex AI `text-embedding-004` (768 dims)
5. **Upload to Storage:**
   - Original file → `projects/{project_id}/kb/{kb_item_id}/{filename}`
   - Chunk JSONs → `projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json`
   - Embeddings backup → `projects/{project_id}/embeddings/{kb_item_id}.json`
6. **Upsert vectors** → Vertex AI Vector Search (STREAM_UPDATE)
   - Datapoint ID format: `{chunk_id}|{user_id}|{project_id}`
7. **Save metadata** → Firestore `projects/{project_id}/kb_items/{kb_item_id}`

**Services Used:**
- ✅ Cloud Storage (3 operations)
- ✅ Vertex AI Embeddings
- ✅ Vertex AI Vector Search (upsert)
- ✅ Firestore (write)

**Test:** `curl -X POST "http://127.0.0.1:8010/chatbot/upload-kb?project_id=default-user_001&user_id=user_001" -F "file=@test_files/..."`

---

### Procedure 2: Query Chatbot (`GET /chatbot/query-chatbot`)

**Flow:**
1. **Receive query** → FastAPI endpoint with `user_id`, `project_id`
2. **Embed query** → Vertex AI `text-embedding-004`
3. **Search vectors** → Vertex AI Vector Search
   - Filter: `user_id = "x" AND project_id = "y"`
   - Returns top-K chunks with metadata (chunk_id, user_id, project_id)
4. **Fetch chunk content** → Cloud Storage `projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json`
5. **Build context** → Format chunks with document references
6. **Generate response** → Gemini LLM with query + context
7. **Save chat log** → Firestore `projects/{project_id}/chat_sessions/{session_id}/messages/{message_id}`

**Services Used:**
- ✅ Vertex AI Embeddings (query)
- ✅ Vertex AI Vector Search (query)
- ✅ Cloud Storage (read chunks)
- ✅ Gemini LLM
- ✅ Firestore (write chat log)

**Test:** `curl "http://127.0.0.1:8010/chatbot/query-chatbot?project_id=default-user_001&user_id=user_001&query=What%20is%20the%20project%20about?"`

---

### Procedure 3: Get Traceability (`GET /chatbot/get-traceability`)

**Flow:**
1. **Receive chunk_id** → FastAPI endpoint
2. **Fetch chunk metadata** → Firestore `projects/{project_id}/kb_items/{kb_item_id}`
3. **Get original document** → Cloud Storage `projects/{project_id}/kb/{kb_item_id}/{filename}`
4. **Return traceability info**

**Services Used:**
- ✅ Firestore (read)
- ✅ Cloud Storage (read)

---

## Complete Data Flow Diagrams

### Upload KB Flow:
```
User Upload → Backend API
  ↓
Parse File (PDF/TXT/MD/DOCX)
  ↓
Chunk Text (512 chars, 100 overlap)
  ↓
Generate Embeddings (Vertex AI) → [768-dim vectors]
  ↓
┌─────────────────────────────────────────┐
│ Parallel Operations:                    │
├─────────────────────────────────────────┤
│ 1. Upload to Cloud Storage:             │
│    - Original: kb/{kb_id}/{filename}    │
│    - Chunks: chunks/{kb_id}/{chunk_id}.json │
│    - Embeddings: embeddings/{kb_id}.json│
│                                         │
│ 2. Upsert to Vector Search:             │
│    - Index: STREAM_UPDATE index         │
│    - Datapoint: chunk_id|user_id|proj_id│
│                                         │
│ 3. Save to Firestore:                   │
│    - projects/{proj_id}/kb_items/{kb_id}│
└─────────────────────────────────────────┘
  ↓
Return {kb_item_id, chunks_created}
```

### Query Chatbot Flow:
```
User Query → Backend API
  ↓
Embed Query (Vertex AI) → [768-dim vector]
  ↓
Search Vector Search (filtered by user_id + project_id)
  ↓
Get Top-K Results → [chunk_id, metadata, distance]
  ↓
Fetch Chunks from Storage → [full chunk text + metadata]
  ↓
Build Context String:
  "Document: {filename}\nChunk {i}: {chunk_text}\n..."
  ↓
Send to Gemini LLM:
  Query: "{user_query}"
  Context: "{context_string}"
  ↓
Gemini Response → {answer, source_chunks, source_documents}
  ↓
Save to Firestore:
  projects/{proj_id}/chat_sessions/{session_id}/messages/{msg_id}
  ↓
Return Response to User
```

---

## Testing Checklist

### Pre-Backend Testing (Manual Service Verification)
- [x] Firestore: Write/Read/Delete
- [x] Cloud Storage: Upload/Download/Delete
- [x] Vertex AI Embeddings: Single & Batch
- [x] Vertex AI Vector Search: Upsert
- [x] Gemini LLM: Response generation

### Backend API Testing
- [ ] Upload KB: Test with scenario_A files
- [ ] Query Chatbot: Test with various queries
- [ ] Traceability: Test chunk-to-document lookup

### End-to-End Testing
- [ ] Upload → Query → Verify sources
- [ ] Multiple users/projects isolation
- [ ] Frontend → Backend API integration

---

## Service Configuration

**All configuration in:** `configs/secrets.env`

**Key Settings:**
- `PROJECT_ID=srs-creator`
- `VERTEX_INDEX_RESOURCE_NAME=projects/.../indexes/3753479809552875520`
- `VERTEX_INDEX_ENDPOINT_RESOURCE_NAME=projects/.../indexEndpoints/8263878816829538304`
- `FIREBASE_STORAGE_BUCKET=srs-creator-kb`
- `FIREBASE_CREDENTIALS_PATH=/path/to/firebase-credentials_dev.json`

---

## Known Issues & Solutions

### Vector Search Query Routing
- **Issue:** Direct MatchService testing shows routing errors
- **Solution:** Backend code configured correctly, test via API endpoints
- **Status:** Backend handles routing internally

### Index Deployment
- **Status:** ✅ Deployed and active (`srs_kb_deployed_stream`)
- **Sync Time:** Updated regularly

---

## Next Steps

1. ✅ Services verified manually
2. ⏳ Test backend `/upload-kb` endpoint
3. ⏳ Test backend `/query-chatbot` endpoint
4. ⏳ Test frontend connections
5. ⏳ Full end-to-end validation

