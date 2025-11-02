# Architecture Flow - Complete Data Pipeline

## KB Upload Flow

```
1. User uploads KB document
   ↓
2. Backend receives file
   ↓
3. Store original KB document → Cloud Storage
   Path: projects/{project_id}/kb/{kb_item_id}/{filename}
   ↓
4. Extract text from document (PDF/TXT/MD/DOCX)
   ↓
5. Chunk text (512 tokens, 100 overlap)
   ↓
6. Store chunks → Cloud Storage (with chunk IDs)
   Path: projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json
   Each chunk contains: chunk_id, chunk_text, chunk_index, metadata
   ↓
7. Generate embeddings for chunks → Vertex AI Embedding API
   ↓
8. Store vector index → Two places:
   
   a) Vertex AI Vector Search
      - Embeddings + metadata (with chunk_id as key)
      - Used for similarity search
   
   b) Cloud Storage (backup)
      Path: projects/{project_id}/embeddings/{kb_item_id}.json
      - Complete embeddings + metadata backup
   ↓
9. Save metadata → Firestore
   Path: projects/{project_id}/kb_items/{kb_item_id}
   Contains: kb_item_id, filename, storage_paths, chunk_ids, counts
```

## Query/Retrieval Flow

```
1. User submits query via frontend
   ↓
2. Frontend → Backend API (POST /chatbot/query)
   ↓
3. Backend embeds query → Vertex AI Embedding API
   ↓
4. Search Vertex AI Vector Search → Get top-K results
   Returns: chunk_ids + metadata (no chunk text)
   ↓
5. Use chunk_ids → Retrieve chunks from Cloud Storage
   Path: projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json
   Get: chunk_text + full metadata
   ↓
6. Package retrieved chunks → Build context string
   Format: [Document: filename, Chunk N] chunk_text
   ↓
7. Attach query + context → Send to LLM (Gemini)
   ↓
8. LLM generates response
   ↓
9. Backend packages response:
   - answer (LLM response)
   - source_chunks (with chunk_ids, text, metadata)
   - source_documents (unique documents referenced)
   ↓
10. Backend → Frontend (JSON response)
   ↓
11. Backend also saves to Firestore
    Path: projects/{project_id}/chat_sessions/{session_id}/messages/{message_id}
    Contains: query, answer, source_chunks, source_documents, timestamp
   ↓
12. Frontend displays:
    - Chat message with answer
    - Expandable source references (chunk-level + document-level)
```

## Storage Locations

### Cloud Storage Structure

```
gs://srs-creator.appspot.com/
├── projects/
│   └── {project_id}/
│       ├── kb/                    # Original KB documents
│       │   └── {kb_item_id}/
│       │       └── {filename}
│       ├── chunks/                 # Individual chunks
│       │   └── {kb_item_id}/
│       │       ├── {chunk_id_1}.json
│       │       ├── {chunk_id_2}.json
│       │       └── ...
│       └── embeddings/             # Embeddings backup
│           └── {kb_item_id}.json
```

### Vertex AI Vector Search

**Index**: `srs-kb-index`

**Structure per vector**:
```json
{
  "id": "vector_id",
  "embedding": [0.1, 0.2, ...],
  "metadata": {
    "user_id": "user_001",
    "chunk_id": "uuid",           // Key for retrieving chunk from Storage
    "project_id": "srs-creator",
    "kb_item_id": "uuid",
    "chunk_index": 0,
    "source_file": "document.pdf",
    "embedding_model": "text-embedding-004"
  }
}
```

## Metadata Filtering (Vertex AI)

Vectors carry metadata tags used for pre-filtering:

Example per vector metadata:
```json
{
  "user_id": "user_001",
  "project_id": "proj_abc",
  "kb_item_id": "<uuid>",
  "chunk_id": "<uuid>",
  "source_file": "<filename>",
  "embedding_model": "text-embedding-004"
}
```

Every search includes a filter expression, e.g.:
```
filter = 'user_id = "user_001" AND project_id = "proj_abc"'
```

This constrains the candidate set before similarity, avoiding cross-user/project pollution while using a single shared index.

### Firestore Collections

```
/projects/{project_id}/
├── kb_items/{kb_item_id}/
│   └── {metadata: kb_item_id, filename, storage_paths, chunk_ids, ...}
└── chat_sessions/{session_id}/
    └── messages/{message_id}/
        └── {query, answer, source_chunks, source_documents, timestamp}
```

## Key Design Points

1. **Chunk IDs are the bridge**: 
   - Vector Search stores chunk_id in metadata
   - Cloud Storage uses chunk_id as filename
   - Enables retrieval after similarity search

2. **Separation of concerns**:
   - Vector Search: Fast similarity matching (embeddings only)
   - Cloud Storage: Actual chunk content retrieval
   - Firestore: Metadata and chat history

3. **Backup strategy**:
   - Full embeddings backup in Cloud Storage
   - Can rebuild Vector Search index from backup if needed

4. **Traceability**:
   - Every response includes source_chunks with chunk_ids
   - Can trace back to original document + chunk position
   - Stored in Firestore for audit trail

---

# Chatbot Traceability System — Detailed Data Flows

Assumptions: temporary fixed login (user_00X/pass_00X), users user_001..user_006. All server-side calls inject `user_id` and `project_id`.

## Login
- Frontend: username/password
- Backend: validate (fixed map), issue session/JWT (local-only)

## Project Creation
- Frontend → Backend: POST /projects/create { user_id, project_name }
- Backend → Firestore: `projects/{project_id}` = { user_id, project_name, created_at }
- Response: { project_id }

## KB Upload
- Frontend → Backend: POST /chatbot/upload-kb (file, project_id)
- Backend (RAGService.upload_kb):
  1) Store original file → Storage `projects/{project_id}/kb/{kb_item_id}/{filename}`
  2) Extract & chunk text (in-memory)
  3) Store chunks → Storage `projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json` with { user_id, project_id }
  4) Embeddings → Vertex AI (`text-embedding-004`)
  5) Index → Vertex AI Vector Search with metadata { user_id, project_id, kb_item_id, chunk_id, ... }
  6) Backup embeddings → Storage `projects/{project_id}/embeddings/{kb_item_id}.json`
  7) Metadata → Firestore `projects/{project_id}/kb_items/{kb_item_id}`

## Chat Query
- Frontend → Backend: POST /chatbot/query { query, project_id, session_id? }
- Backend (RAGService.query_chatbot):
  1) Embed query → Vertex AI
  2) Vector Search with filter: `user_id = "<user_id>" AND project_id = "<project_id>"`
  3) Retrieve chunks via chunk_id → Storage `projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json`
  4) Build context; call Gemini; get answer
  5) Return { answer, source_chunks, source_documents }
  6) Save → Firestore `projects/{project_id}/chat_sessions/{session_id}/messages/{message_id}`

---

# Final SRS System — Detailed Data Flows

Uses the same login, project creation, KB upload, chunking, embeddings, storage, chatbot traceability. Adds SRS artifacts and event logging.

## SRS JSON Lifecycle
- Create/Update SRS document:
  - Firestore: `projects/{project_id}/srs_documents/{srs_id}` (or `current`)
  - Storage backup: `projects/{project_id}/srs/{srs_id}.json`
- Frontend renders SRS + side panel (toggle: clarifications / evidence)

## Clarification Mode (Solo)
- Frontend (Whisper STT in-browser) → text
- Backend: save clarification Q/A
  - Firestore: `projects/{project_id}/clarifications/{question_id}`
  - Update SRS JSON and optionally store backup in Storage

## Evidence Traceability in SRS View
- Reference KB evidence using { kb_item_id, chunk_id, filename, chunk_index }
- Display collapsible evidence per SRS section

## Event Log (Chronological Changes)
- Firestore: `projects/{project_id}/events/{event_id}`
- Event types: PROJECT_CREATED, KB_UPLOADED, CHUNKS_STORED, EMBEDDINGS_INDEXED, CHAT_ASKED, CHAT_ANSWERED, SRS_CREATED, SRS_UPDATED, CLARIFICATION_ASKED, CLARIFICATION_ANSWERED, EVIDENCE_ATTACHED, VIEW_MODE_TOGGLED
- Payload: { user_id, project_id, entity_ids, paths, diff?, timestamp }
- Optional Storage backup: `projects/{project_id}/event_logs/{event_id}.json`

## Summary Documents
- Backend generates pre-call summaries (what we know / don’t know, pending clarifications, key evidence)
- Firestore: `projects/{project_id}/summaries/{summary_id}`
- Storage backup: `projects/{project_id}/summaries/{summary_id}.json`

## Live Client Call Mode (Future)
- Real-time notes update SRS JSON and Event Log (same persistence model)

## Enforcement
- Always add `user_id`, `project_id` to:
  - Vector metadata (pre-filtering)
  - Firestore documents
  - Storage paths
- Use Vertex AI filter on every search:
  - `filter = 'user_id = "<user_id>" AND project_id = "<project_id>"'`
