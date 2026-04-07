"""AuditLog model - Track all operations for compliance"""
from sqlalchemy import Column, String, Integer, DateTime, JSON, Text
from sqlalchemy.sql import func
from app.database import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(String(255), nullable=True, index=True)
    
    # Operation details
    operation = Column(String(100), nullable=False, index=True)
    actor = Column(String(255), nullable=True)  # User or system identifier
    
    # Request/Response
    request_data = Column(JSON, nullable=True)
    response_data = Column(JSON, nullable=True)
    
    # Data changes (for edit operations)
    old_value = Column(JSON, nullable=True)
    new_value = Column(JSON, nullable=True)
    
    # Additional context
    ip_address = Column(String(45), nullable=True)  # IPv4 or IPv6
    user_agent = Column(String(512), nullable=True)
    
    # Status
    status_code = Column(Integer, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, server_default=func.now(), index=True)
    
    def __repr__(self):
        return f"<AuditLog(operation={self.operation}, claim_id={self.claim_id}, created_at={self.created_at})>"
