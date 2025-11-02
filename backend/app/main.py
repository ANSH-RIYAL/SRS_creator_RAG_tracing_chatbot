"""Main FastAPI application."""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import logging

from app.api.routers.chatbot import router as chatbot_router
from app.api.routers.health import router as health_router
from app.services.firebase_client import initialize_firebase, ensure_default_project

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="SRS Creator RAG Chatbot API",
    description="RAG-powered chatbot API with evidence traceability",
    version="1.0.0"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://srs-creator-app.web.app"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(chatbot_router)

# Initialize services
@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    try:
        initialize_firebase()
        logger.info("✅ Backend initialized successfully")
        # Seed default projects for test users
        for uid in [f"user_{i:03d}" for i in range(1, 7)]:
            try:
                ensure_default_project(uid)
            except Exception as se:
                logger.warning(f"Default project seeding failed for {uid}: {se}")
    except Exception as e:
        logger.error(f"Failed to initialize backend: {e}")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "SRS Creator RAG Chatbot API",
        "version": "1.0.0",
        "docs": "/docs"
    }
