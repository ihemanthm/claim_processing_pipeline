"""Claim model - Core claim document record"""
from sqlalchemy import Column, String, DateTime, Integer, Enum
from sqlalchemy.sql import func
from app.database import Base
from datetime import datetime
import enum


class ClaimStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class Claim(Base):
    __tablename__ = "claims"
    
    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(String(255), unique=True, index=True, nullable=False)
    file_path = Column(String(512), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    total_pages = Column(Integer, nullable=True)
    status = Column(Enum(ClaimStatus), default=ClaimStatus.PENDING, index=True)
    job_id = Column(String(255), nullable=True, index=True)  # Celery task ID
    
    # Processing metadata
    processing_started_at = Column(DateTime, nullable=True)
    processing_completed_at = Column(DateTime, nullable=True)
    processing_time_seconds = Column(Integer, nullable=True)
    
    # Error tracking
    error_message = Column(String(1024), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<Claim(claim_id={self.claim_id}, status={self.status})>"
