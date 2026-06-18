"""
Praeco — Citation Economy API
FastAPI Application Entry Point
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api import query, stats, sources, payments, stream
from app.models.database import init_db
from app.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL),
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifecycle management."""
    logger.info("🏛️  Praeco starting up...")
    
    # Initialize database
    await init_db()
    logger.info("✅ Database initialized")
    
    # Log configuration
    logger.info(f"🌐 Environment: {settings.ENVIRONMENT}")
    logger.info(f"⛓️  Arc Network: {settings.ARC_NETWORK}")
    logger.info(f"💰 Default budget: ${settings.DEFAULT_QUERY_BUDGET}")
    
    yield
    
    logger.info("👋 Praeco shutting down...")


app = FastAPI(
    title="Praeco API",
    description="AI answer engine that pays creators for every citation",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_URL, "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(query.router, prefix="/api", tags=["Query"])
app.include_router(stats.router, prefix="/api", tags=["Stats"])
app.include_router(sources.router, prefix="/api", tags=["Sources"])
app.include_router(payments.router, prefix="/api", tags=["Payments"])
app.include_router(stream.router, prefix="/api", tags=["Stream"])


@app.get("/")
async def root():
    return {
        "name": "Praeco",
        "tagline": "The herald was paid for every retelling, not only the first.",
        "version": "1.0.0",
        "docs": "/docs",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "environment": settings.ENVIRONMENT,
        "arc_network": settings.ARC_NETWORK,
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={"error": "Internal server error", "detail": str(exc)},
    )
