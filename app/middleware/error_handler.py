"""Global error handling middleware"""
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from datetime import datetime

from app.utils.errors import ClaimProcessingException
from app.utils.logging import get_logger

logger = get_logger(__name__)


class ErrorHandlerMiddleware(BaseHTTPMiddleware):
    """
    Global error handler middleware.
    Converts exceptions to proper JSON responses.
    """
    
    async def dispatch(self, request: Request, call_next):
        try:
            response = await call_next(request)
            return response
        
        except ClaimProcessingException as e:
            logger.error(
                "Claim processing error",
                error=e.message,
                error_code=e.error_code
            )
            return JSONResponse(
                status_code=400,
                content={
                    "error": e.error_code,
                    "message": e.message,
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
        
        except Exception as e:
            logger.error(
                "Unexpected error",
                error=str(e),
                error_type=type(e).__name__
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": "INTERNAL_SERVER_ERROR",
                    "message": "An unexpected error occurred",
                    "timestamp": datetime.utcnow().isoformat(),
                }
            )
