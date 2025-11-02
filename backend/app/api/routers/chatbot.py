"""Chatbot API router."""
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import Optional

from app.models.schemas import (
    UploadKBRequest,
    UploadKBResponse,
    QueryChatbotRequest,
    QueryChatbotResponse
)
from app.services.rag_service import get_rag_service

router = APIRouter(prefix="/chatbot", tags=["chatbot"])


@router.post("/upload-kb", response_model=UploadKBResponse)
async def upload_kb(
    file: UploadFile = File(...),
    project_id: str = None,
    user_id: str = "user_001"
):
    """Upload a KB file and process it for RAG.
    
    Args:
        file: KB file (PDF, TXT, MD, DOCX)
        project_id: Project ID
        
    Returns:
        Upload response with metadata
    """
    if not project_id:
        raise HTTPException(status_code=400, detail="project_id is required")
    
    # Read file content
    content = await file.read()
    
    # Get RAG service
    rag_service = get_rag_service()
    
    # Upload KB
    try:
        result = rag_service.upload_kb(project_id, user_id, content, file.filename)
        return UploadKBResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/query", response_model=QueryChatbotResponse)
async def query_chatbot(request: QueryChatbotRequest):
    """Query the chatbot with RAG.
    
    Args:
        request: Query request with query string and project ID
        
    Returns:
        Response with answer and source references
    """
    # Get RAG service
    rag_service = get_rag_service()
    
    # Query chatbot
    try:
        # Use user_id from request (in production, validate against session/auth)
        result = rag_service.query_chatbot(
            project_id=request.project_id,
            user_id=request.user_id,
            query=request.query,
            session_id=request.session_id
        )
        return QueryChatbotResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
