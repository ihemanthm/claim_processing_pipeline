"""Structured logging configuration"""
import logging
import structlog
from app.config import settings

# Configure structlog
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer()
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    cache_logger_on_first_use=True,
)

# Configure standard logging
logging.basicConfig(
    format="%(message)s",
    level=settings.log_level,
)


def get_logger(name: str):
    """Get a structlog logger instance"""
    return structlog.get_logger(name)


def log_claim_operation(logger, operation: str, claim_id: str, **kwargs):
    """Standardized logging for claim operations"""
    logger.info(
        operation,
        claim_id=claim_id,
        **kwargs
    )
