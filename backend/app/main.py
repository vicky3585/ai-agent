
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.logger import setup_logging
from app.api import chat_router, conversations_router, runs_router, files_router
from app.api.approvals import router as approvals_router
from app.api.ci import router as ci_router
from app.api.preview import router as preview_router
from app.api.phase5_deployment import router as phase5_deployment_router
from app.api.phase5_reports import router as phase5_reports_router
from app.api.templates import router as templates_router
from app.api.analytics import router as analytics_router
from app.agent.workspace import WorkspaceManager

# Setup logging
setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifespan event handler for startup and shutdown"""
    # Startup
    logger.info("🚀 Starting FVS-Agent...")
    
    # Initialize workspace
    workspace_manager = WorkspaceManager()
    logger.info(f"✅ Workspace initialized at: {workspace_manager.base_workspace_dir}")
    
    # Check OpenAI API key
    if settings.OPENAI_API_KEY:
        logger.info("✅ OpenAI API key configured")
    else:
        logger.warning("⚠️ OpenAI API key not configured - agent will not work!")
    
    yield
    
    # Shutdown
    logger.info("👋 Shutting down FVS-Agent...")


# Create FastAPI app
app = FastAPI(
    title=settings.API_TITLE,
    version=settings.API_VERSION,
    description=settings.API_DESCRIPTION,
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(chat_router)
app.include_router(conversations_router)
app.include_router(runs_router)
app.include_router(files_router)
app.include_router(approvals_router)
app.include_router(ci_router)
app.include_router(preview_router)

# Phase 5 routers
app.include_router(phase5_deployment_router)
app.include_router(phase5_reports_router)

# Phase 6 routers
app.include_router(templates_router)
app.include_router(analytics_router)


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "FVS-Agent API",
        "version": settings.API_VERSION,
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    
    logger.info(f"Starting server on {settings.HOST}:{settings.PORT}")
    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=settings.RELOAD
    )
