"""
FastAPI application factory
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os

from app.config import settings
from app.database import Base, engine, SessionLocal
from app.middleware.audit import AuditMiddleware
from app.middleware.error_handler import ErrorHandlerMiddleware


# Lifespan context manager for startup/shutdown
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan events"""
    # Startup
    print("🚀 Starting Claim Processing Pipeline...")
    
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    print("✅ Database tables initialized")
    
    yield
    
    # Shutdown
    print("🛑 Shutting down application...")


def create_app() -> FastAPI:
    """
    Application factory - creates and configures FastAPI app
    """
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description="Claim Processing Pipeline - PDF document extraction using LangGraph and Gemini API",
        lifespan=lifespan,
    )
    
    # Middleware
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Trusted Host
    # Allow all hosts in production (Render, localhost, etc.)
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["*"]  # Allow all hosts - CORS is handled separately
    )
    
    # Custom middleware
    app.add_middleware(ErrorHandlerMiddleware)
    app.add_middleware(AuditMiddleware)
    
    # Routes
    from app.api import routes
    app.include_router(routes.router)
    
    # Root endpoint (for Render health checks)
    @app.get("/", tags=["Health"])
    async def root():
        """Root endpoint - returns service info"""
        return {
            "message": f"{settings.app_name} v{settings.app_version}",
            "status": "ready",
            "docs": "/docs",
            "health": "/health",
        }
    
    # Health check
    @app.get("/health", tags=["Health"])
    async def health_check():
        """Health check endpoint"""
        return {
            "status": "healthy",
            "service": settings.app_name,
            "version": settings.app_version,
        }
    
    return app


# Create app instance
app = create_app()


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug
    )
