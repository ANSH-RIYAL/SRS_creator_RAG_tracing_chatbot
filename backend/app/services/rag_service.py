"""RAG service for orchestrating retrieval and generation."""
import uuid
from typing import List, Dict, Any, Optional
import logging

from app.services.firebase_client import (
    get_firestore_client,
    save_kb_metadata,
    save_chat_message,
    upload_file_to_storage
)
from app.services.vertex_ai_client import get_vertex_embedding_client
from app.services.pinecone_client import get_pinecone_client
from app.services.llm_service import get_llm_service
from app.models.schemas import SourceChunk, SourceDocument

logger = logging.getLogger(__name__)


class RAGService:
    """RAG orchestration service."""
    
    def __init__(self):
        self.embedding_client = get_vertex_embedding_client()  # Vertex AI for embeddings
        self.vector_store = get_pinecone_client()  # Pinecone for vector storage/retrieval
        self.llm_service = get_llm_service()
        self.chunk_size = 512
        self.chunk_overlap = 100
        
    def upload_kb(
        self,
        project_id: str,
        user_id: str,
        file_content: bytes,
        filename: str
    ) -> Dict[str, Any]:
        """Upload and process a KB file.
        
        Flow:
        1. Store original KB document in Cloud Storage
        2. Extract text and chunk it
        3. Store chunks in Cloud Storage (with chunk IDs)
        4. Generate embeddings for chunks
        5. Store embeddings/vector index in Pinecone (with chunk IDs)
        6. Backup embeddings to Cloud Storage
        7. Save metadata to Firestore
        
        Args:
            project_id: Project ID
            file_content: File bytes
            filename: Original filename
            
        Returns:
            Upload result with metadata
        """
        kb_item_id = str(uuid.uuid4())
        
        try:
            # STEP 1: Store original KB document in Cloud Storage
            storage_path = f"projects/{project_id}/kb/{kb_item_id}/{filename}"
            upload_file_to_storage(storage_path, file_content, "application/octet-stream")
            logger.info(f"✅ Stored original KB document: {storage_path}")
            
            # STEP 2: Extract text and chunk it
            text = self._extract_text(file_content, filename)
            chunks = self._chunk_text(text)
            logger.info(f"✅ Chunked into {len(chunks)} chunks")
            
            # STEP 3: Store chunks in Cloud Storage (with chunk IDs)
            import json
            chunk_ids = []
            for i, chunk in enumerate(chunks):
                chunk_id = str(uuid.uuid4())
                chunk_ids.append(chunk_id)
                
                # Store individual chunk in Storage
                chunk_data = {
                    "chunk_id": chunk_id,
                    "kb_item_id": kb_item_id,
                    "chunk_index": i,
                    "chunk_text": chunk['text'],
                    "filename": filename,
                    "project_id": project_id,
                    "user_id": user_id
                }
                chunk_json = json.dumps(chunk_data, indent=2).encode('utf-8')
                chunk_storage_path = f"projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json"
                upload_file_to_storage(chunk_storage_path, chunk_json, "application/json")
            
            logger.info(f"✅ Stored {len(chunks)} chunks in Cloud Storage")
            
            # STEP 4: Generate embeddings for chunks using Vertex AI
            chunk_texts = [chunk['text'] for chunk in chunks]
            embeddings = self.embedding_client.create_embeddings(chunk_texts)
            logger.info(f"✅ Generated {len(embeddings)} embeddings using Vertex AI")
            
            # STEP 5: Prepare vector metadata for Pinecone
            vector_metadata = []
            for i, (chunk_id, embedding, chunk) in enumerate(zip(chunk_ids, embeddings, chunks)):
                metadata = {
                    "user_id": user_id,
                    "chunk_id": chunk_id,  # Used as vector ID in Pinecone
                    "project_id": project_id,
                    "kb_item_id": kb_item_id,
                    "chunk_index": i,
                    "source_file": filename,
                    "embedding_model": "text-embedding-004",
                    # Note: chunk_text not stored in vector store, retrieved via chunk_id from Storage
                }
                vector_metadata.append({
                    'embedding': embedding,
                    'metadata': metadata
                })
            
            # Insert into Pinecone vector store
            self.vector_store.upsert_vectors(
                vectors=[item['embedding'] for item in vector_metadata],
                metadata=[item['metadata'] for item in vector_metadata]
            )
            logger.info(f"✅ Inserted vectors into Pinecone")
            
            # STEP 6: Backup embeddings/index to Cloud Storage
            embeddings_backup = {
                "kb_item_id": kb_item_id,
                "filename": filename,
                "chunks": [
                    {
                        "chunk_id": chunk_id,
                        "embedding": embedding.tolist() if hasattr(embedding, 'tolist') else embedding,
                        "metadata": meta['metadata']
                    }
                    for chunk_id, embedding, meta in zip(chunk_ids, embeddings, vector_metadata)
                ],
                "created_at": None  # Will be set by client
            }
            embeddings_json = json.dumps(embeddings_backup, indent=2).encode('utf-8')
            embeddings_storage_path = f"projects/{project_id}/embeddings/{kb_item_id}.json"
            upload_file_to_storage(embeddings_storage_path, embeddings_json, "application/json")
            logger.info(f"✅ Backed up embeddings to Cloud Storage")
            
            # STEP 7: Save metadata to Firestore
            from firebase_admin import firestore
            firestore_metadata = {
                "kb_item_id": kb_item_id,
                "filename": filename,
                "storage_path": storage_path,
                "chunks_count": len(chunks),
                "chunk_ids": chunk_ids,  # Store chunk IDs for reference
                "chunks_storage_path": f"projects/{project_id}/chunks/{kb_item_id}/",
                "embeddings_storage_path": embeddings_storage_path,
                "user_id": user_id,
                "created_at": firestore.SERVER_TIMESTAMP
            }
            save_kb_metadata(project_id, kb_item_id, firestore_metadata)
            logger.info(f"✅ Saved metadata to Firestore")
            
            logger.info(f"✅ Successfully uploaded KB: {kb_item_id} with {len(chunks)} chunks")
            
            return {
                "kb_item_id": kb_item_id,
                "chunks_created": len(chunks),
                "index_id": "srs-kb-index"
            }
            
        except Exception as e:
            logger.error(f"Failed to upload KB: {e}")
            raise
    
    def query_chatbot(
        self,
        project_id: str,
        user_id: str,
        query: str,
        session_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Query the chatbot with RAG.
        
        Flow:
        1. Embed user query
        2. Search Vertex AI Vector Search → Get chunk IDs + metadata
        3. Use chunk IDs → Retrieve chunks from Cloud Storage
        4. Package chunks into context
        5. Attach query + context → Generate LLM response
        6. Return response (answer + source chunks)
        7. Save to Firestore (via save_chat_message)
        
        Args:
            project_id: Project ID
            query: User query
            session_id: Optional session ID
            
        Returns:
            Response with answer and sources
        """
        if not session_id:
            session_id = str(uuid.uuid4())
        
        try:
            # STEP 1: Embed query using Vertex AI
            query_embedding = self.embedding_client.create_query_embedding(query)
            logger.info(f"✅ Embedded query using Vertex AI")
            
            # STEP 2: Search Pinecone vector store → Get chunk IDs
            filter_expression = f'user_id = "{user_id}" AND project_id = "{project_id}"'
            search_results = self.vector_store.search_vectors(
                query_embedding,
                top_k=5,
                filter_expression=filter_expression
            )
            logger.info(f"✅ Found {len(search_results)} similar chunks from Pinecone")
            
            # STEP 3: Use chunk IDs to retrieve chunks from Cloud Storage
            from app.services.firebase_client import download_file_from_storage
            import json
            
            context_chunks = []
            for result in search_results:
                chunk_id = result.get('metadata', {}).get('chunk_id')
                if not chunk_id:
                    # Fallback: use metadata directly if chunk_id not found
                    chunk_data = {
                        'text': result.get('chunk_text', ''),
                        'metadata': result.get('metadata', {})
                    }
                    context_chunks.append(chunk_data)
                    continue
                
                # Retrieve chunk from Cloud Storage using chunk_id
                kb_item_id = result.get('metadata', {}).get('kb_item_id', '')
                chunk_storage_path = f"projects/{project_id}/chunks/{kb_item_id}/{chunk_id}.json"
                
                try:
                    chunk_bytes = download_file_from_storage(chunk_storage_path)
                    chunk_data = json.loads(chunk_bytes.decode('utf-8'))
                    
                    context_chunks.append({
                        'text': chunk_data.get('chunk_text', ''),
                        'metadata': {
                            'chunk_id': chunk_id,
                            'kb_item_id': chunk_data.get('kb_item_id', ''),
                            'chunk_index': chunk_data.get('chunk_index', 0),
                            'source_file': chunk_data.get('filename', '')
                        }
                    })
                    logger.info(f"✅ Retrieved chunk {chunk_id} from Storage")
                except Exception as e:
                    logger.warning(f"Failed to retrieve chunk {chunk_id} from Storage: {e}")
                    # Fallback to metadata if retrieval fails
                    context_chunks.append({
                        'text': result.get('chunk_text', ''),
                        'metadata': result.get('metadata', {})
                    })
            
            # STEP 4: Package chunks into context string
            context = "\n\n".join([
                f"[Document: {chunk['metadata'].get('source_file', 'unknown')}, Chunk {chunk['metadata'].get('chunk_index', 0)}]\n{chunk['text']}"
                for chunk in context_chunks
            ])
            
            # STEP 5: Generate LLM response (query + context)
            answer = self.llm_service.generate_response(query, context, provider="gemini")
            logger.info(f"✅ Generated LLM response")
            
            # STEP 6: Format source chunks for response
            # Create a map from chunk_id to search result for score lookup
            result_map = {r['metadata']['chunk_id']: r for r in search_results if r.get('metadata', {}).get('chunk_id')}
            
            source_chunks = []
            for chunk in context_chunks:
                chunk_id = chunk['metadata'].get('chunk_id', str(uuid.uuid4()))
                # Get score from search result if available
                score = result_map.get(chunk_id, {}).get('score', 0.9) if chunk_id in result_map else 0.9
                
                source_chunks.append(SourceChunk(
                    chunk_id=chunk_id,
                    chunk_text=chunk['text'],
                    chunk_index=chunk['metadata'].get('chunk_index', 0),
                    score=float(score),  # Pinecone returns similarity score (0-1)
                    document_id=chunk['metadata'].get('kb_item_id'),
                    filename=chunk['metadata'].get('source_file')
                ))
            
            # Get unique source documents
            source_docs = self._extract_source_documents(source_chunks)
            
            # STEP 7: Save chat message to Firestore
            from firebase_admin import firestore
            message = {
                "query": query,
                "answer": answer,
                "source_chunks": [chunk.model_dump() if hasattr(chunk, 'model_dump') else chunk.dict() for chunk in source_chunks],
                "source_documents": [doc.model_dump() if hasattr(doc, 'model_dump') else doc.dict() for doc in source_docs],
                "timestamp": firestore.SERVER_TIMESTAMP
            }
            save_chat_message(project_id, session_id, message)
            logger.info(f"✅ Saved chat message to Firestore")
            
            return {
                "answer": answer,
                "source_chunks": source_chunks,
                "source_documents": source_docs,
                "session_id": session_id
            }
            
        except Exception as e:
            logger.error(f"Failed to query chatbot: {e}")
            raise
    
    def _extract_text(self, file_content: bytes, filename: str) -> str:
        """Extract text from file based on extension."""
        extension = filename.split('.')[-1].lower()
        
        if extension == 'pdf':
            return self._extract_from_pdf(file_content)
        elif extension in ['txt', 'md']:
            return file_content.decode('utf-8')
        elif extension == 'docx':
            return self._extract_from_docx(file_content)
        else:
            return file_content.decode('utf-8', errors='ignore')
    
    def _extract_from_pdf(self, content: bytes) -> str:
        """Extract text from PDF."""
        try:
            import PyPDF2
            from io import BytesIO
            
            pdf_reader = PyPDF2.PdfReader(BytesIO(content))
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            logger.error(f"Failed to extract PDF: {e}")
            return ""
    
    def _extract_from_docx(self, content: bytes) -> str:
        """Extract text from DOCX."""
        try:
            import docx
            from io import BytesIO
            
            doc = docx.Document(BytesIO(content))
            text = "\n".join([para.text for para in doc.paragraphs])
            return text
        except Exception as e:
            logger.error(f"Failed to extract DOCX: {e}")
            return ""
    
    def _chunk_text(self, text: str) -> List[Dict[str, str]]:
        """Chunk text into smaller pieces."""
        chunks = []
        words = text.split()
        
        current_chunk = []
        current_length = 0
        
        for word in words:
            current_chunk.append(word)
            current_length += len(word) + 1
            
            if current_length >= self.chunk_size:
                chunk_text = " ".join(current_chunk)
                chunks.append({'text': chunk_text})
                
                # Handle overlap
                overlap_words = current_chunk[-self.chunk_overlap:] if len(current_chunk) >= self.chunk_overlap else current_chunk
                current_chunk = overlap_words
                current_length = sum(len(w) + 1 for w in current_chunk)
        
        # Add last chunk
        if current_chunk:
            chunk_text = " ".join(current_chunk)
            chunks.append({'text': chunk_text})
        
        return chunks
    
    def _extract_source_documents(self, source_chunks: List[SourceChunk]) -> List[SourceDocument]:
        """Extract unique source documents from chunks."""
        doc_map = {}
        
        for chunk in source_chunks:
            if chunk.document_id and chunk.filename:
                if chunk.document_id not in doc_map:
                    doc_map[chunk.document_id] = SourceDocument(
                        document_id=chunk.document_id,
                        filename=chunk.filename,
                        metadata={}
                    )
        
        return list(doc_map.values())


# Global service instance
_rag_service = None


def get_rag_service() -> RAGService:
    """Get global RAG service instance."""
    global _rag_service
    if _rag_service is None:
        _rag_service = RAGService()
    return _rag_service
