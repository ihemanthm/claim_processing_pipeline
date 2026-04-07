"""Audit middleware for logging all operations"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from datetime import datetime
import json
from sqlalchemy.orm import Session

from app.database import SessionLocal
from app.models.audit_log import AuditLog
from app.utils.logging import get_logger

logger = get_logger(__name__)


class AuditMiddleware(BaseHTTPMiddleware):
    """
    Middleware to log all API operations for audit trail.
    Tracks: method, endpoint, status, user, timestamp, etc.
    """
    
    async def dispatch(self, request: Request, call_next):
        """Process request and log audit"""
        
        # Skip health checks and documentation
        if request.url.path in ["/health", "/docs", "/redoc", "/openapi.json"]:
            return await call_next(request)
        
        # Extract metadata
        method = request.method
        path = request.url.path
        ip_address = request.client.host if request.client else None
        user_agent = request.headers.get("user-agent", "")
        
        # Extract claim_id from path or query params if available
        claim_id = request.query_params.get("claim_id")
        if not claim_id and "claim_id" in path:
            # Try to extract from path
            parts = path.split("/")
            for i, part in enumerate(parts):
                if part == "claim_id" and i + 1 < len(parts):
                    claim_id = parts[i + 1]
                    break
        
        try:
            # Get response
            response = await call_next(request)
            status_code = response.status_code
            
            # Log audit entry
            try:
                db = SessionLocal()
                audit_log = AuditLog(
                    claim_id=claim_id,
                    operation=f"{method} {path}",
                    actor="API_USER",
                    ip_address=ip_address,
                    user_agent=user_agent,
                    status_code=status_code,
                )
                db.add(audit_log)
                db.commit()
                db.close()
            except Exception as e:
                logger.warning("Failed to log audit entry", error=str(e))
            
            return response
        
        except Exception as e:
            logger.error("Error in audit middleware", error=str(e))
            raise
