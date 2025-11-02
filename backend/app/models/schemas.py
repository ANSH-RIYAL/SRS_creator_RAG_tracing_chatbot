"""Pydantic schemas for API requests and responses."""
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from datetime import datetime


class UploadKBRequest(BaseModel):
    """Request schema for KB upload."""
    project_id: str = Field(..., description="Project ID")
    file_name: Optional[str] = Field(None, description="Original filename")


class UploadKBResponse(BaseModel):
    """Response schema for KB upload."""
    kb_item_id: str = Field(..., description="Uploaded KB item ID")
    chunks_created: int = Field(..., description="Number of chunks created")
    index_id: str = Field(default="pinecone", description="Vector store name (Pinecone)")
    timestamp: datetime = Field(default_factory=datetime.now)


class SourceChunk(BaseModel):
    """Schema for a source chunk with metadata."""
    chunk_id: str = Field(..., description="Chunk ID")
    chunk_text: str = Field(..., description="Chunk text content")
    chunk_index: int = Field(..., description="Position in document")
    score: float = Field(..., description="Relevance score")
    document_id: Optional[str] = Field(None, description="Source document ID")
    filename: Optional[str] = Field(None, description="Source filename")


class SourceDocument(BaseModel):
    """Schema for source document metadata."""
    document_id: str = Field(..., description="Document ID")
    filename: str = Field(..., description="Original filename")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Document metadata")


class QueryChatbotRequest(BaseModel):
    """Request schema for chatbot query."""
    query: str = Field(..., description="User query")
    project_id: str = Field(..., description="Project ID to search in")
    user_id: str = Field(..., description="User ID for data isolation")
    session_id: Optional[str] = Field(None, description="Chat session ID")


class QueryChatbotResponse(BaseModel):
    """Response schema for chatbot query."""
    answer: str = Field(..., description="Chatbot response")
    source_chunks: List[SourceChunk] = Field(..., description="Source chunks used for answer")
    source_documents: List[SourceDocument] = Field(..., description="Source documents")
    session_id: Optional[str] = Field(None, description="Chat session ID")
    timestamp: datetime = Field(default_factory=datetime.now)


class TraceabilityRequest(BaseModel):
    """Request schema for getting traceability info."""
    chunk_id: str = Field(..., description="Chunk ID")


class TraceabilityResponse(BaseModel):
    """Response schema for traceability info."""
    chunk_id: str = Field(..., description="Chunk ID")
    document_path: str = Field(..., description="Path to document in Firebase Storage")
    chunk_index: int = Field(..., description="Position in document")
    embedding_metadata: Dict[str, Any] = Field(..., description="Embedding metadata")
    created_at: datetime = Field(..., description="Creation timestamp")


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = Field(default="healthy")
    timestamp: datetime = Field(default_factory=datetime.now)
    services: Dict[str, str] = Field(default_factory=dict)

