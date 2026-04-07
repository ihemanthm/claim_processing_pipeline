"""ManualReviewQueue model - Track extractions needing human review"""
from sqlalchemy import Column, String, Integer, DateTime, JSON, Float, Enum
from sqlalchemy.sql import func
from app.database import Base
import enum


class ReviewStatus(str, enum.Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    PARTIALLY_CORRECTED = "partially_corrected"


class ManualReviewQueue(Base):
    __tablename__ = "manual_review_queue"
    
    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(String(255), unique=True, index=True, nullable=False)
    
    # Flagged data
    flagged_fields = Column(JSON, nullable=False)  # Array of low-confidence fields
    # Example: [
    #   {"field": "patient_name", "value": "John Doe", "confidence": 0.45},
    #   {"field": "date_of_birth", "value": "1990-05-15", "confidence": 0.60}
    # ]
    
    # Review metadata
    overall_confidence = Column(Float, nullable=False)
    status = Column(Enum(ReviewStatus), default=ReviewStatus.PENDING, index=True)
    
    # Reviewer information
    reviewer_name = Column(String(255), nullable=True)
    reviewer_notes = Column(String(1024), nullable=True)
    
    # Corrections if any
    corrected_fields = Column(JSON, nullable=True)  # User-corrected values
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    reviewed_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<ManualReviewQueue(claim_id={self.claim_id}, status={self.status})>"
