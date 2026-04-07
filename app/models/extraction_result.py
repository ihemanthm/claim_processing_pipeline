"""ExtractionResult model - Store extracted data from claims"""
from sqlalchemy import Column, String, Integer, DateTime, JSON, Float
from sqlalchemy.sql import func
from app.database import Base


class ExtractionResult(Base):
    __tablename__ = "extraction_results"
    
    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(String(255), unique=True, index=True, nullable=False)
    
    # Segregation metadata
    segregation_result = Column(JSON, nullable=True)  # Page classifications
    segregation_confidence = Column(Float, default=0.0)
    
    # Extracted data from agents
    id_data = Column(JSON, nullable=True)  # From ID Agent
    id_confidence = Column(Float, default=0.0)
    
    discharge_data = Column(JSON, nullable=True)  # From Discharge Agent
    discharge_confidence = Column(Float, default=0.0)
    
    itemized_bill_data = Column(JSON, nullable=True)  # From Itemized Agent
    itemized_confidence = Column(Float, default=0.0)
    
    # Final aggregated result
    final_aggregation = Column(JSON, nullable=True)
    overall_confidence = Column(Float, default=0.0)
    
    # Validation results
    validation_errors = Column(JSON, nullable=True)  # Array of validation issues
    validation_warnings = Column(JSON, nullable=True)  # Array of warnings
    
    # Processing metadata
    api_calls_made = Column(Integer, default=0)
    tokens_used = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    updated_at = Column(DateTime, server_default=func.now(), onupdate=func.now())
    
    def __repr__(self):
        return f"<ExtractionResult(claim_id={self.claim_id}, confidence={self.overall_confidence})>"
