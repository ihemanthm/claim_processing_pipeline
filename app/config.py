"""
Application configuration using Pydantic Settings.
Supports environment variables and .env file loading.
"""
from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    """Application settings"""
    
    # App metadata
    app_name: str = "Claim Processing Pipeline"
    app_version: str = "1.0.0"
    debug: bool = False
    log_level: str = "INFO"
    
    # Database
    database_url: str = "postgresql://user:password@localhost:5432/claim_db"
    database_echo: bool = False
    
    # Redis
    redis_url: str = "redis://localhost:6379/0"
    
    # Gemini API
    gemini_api_key: str = ""
    
    # Celery
    celery_broker_url: str = "redis://localhost:6379/0"
    celery_result_backend: str = "redis://localhost:6379/0"
    
    # Webhooks
    webhook_secret: str = "your_webhook_secret_key"
    webhook_retry_attempts: int = 3
    
    # File Upload
    max_upload_size_mb: int = 50
    temp_file_path: str = "./temp_uploads"
    
    # Processing
    claim_processing_timeout_seconds: int = 120
    sync_processing_timeout_seconds: int = 120
    
    # Audit
    audit_log_retention_days: int = 90
    
    # Manual Review
    confidence_threshold_manual_review: float = 0.75
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
