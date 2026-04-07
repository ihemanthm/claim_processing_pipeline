"""Pydantic schemas for request/response validation"""
from pydantic import BaseModel, Field, ConfigDict
from typing import Optional, List, Dict, Any
from datetime import datetime


# ============================================================================
# REQUEST SCHEMAS
# ============================================================================

class ProcessClaimRequest(BaseModel):
    """Request schema for synchronous claim processing"""
    claim_id: str = Field(..., description="Unique claim identifier")
    # file is handled by FastAPI UploadFile separately


class ProcessClaimAsyncRequest(BaseModel):
    """Request schema for asynchronous claim processing"""
    claim_id: str = Field(..., description="Unique claim identifier")
    webhook_url: Optional[str] = Field(None, description="Optional webhook URL for completion notification")


class ProcessBatchRequest(BaseModel):
    """Request schema for batch processing"""
    claims: List[Dict[str, str]] = Field(..., description="List of {claim_id: string}")


# ============================================================================
# CONFIDENCE SCORE SCHEMAS
# ============================================================================

class FieldConfidenceScore(BaseModel):
    """Confidence score for a single field"""
    field: str
    confidence: float = Field(..., ge=0.0, le=1.0)
    reasoning: Optional[str] = None


class ExtractionConfidenceScores(BaseModel):
    """Confidence scores for extracted data"""
    segregation: Optional[float] = Field(None, ge=0.0, le=1.0)
    id_extraction: Optional[float] = Field(None, ge=0.0, le=1.0)
    discharge_extraction: Optional[float] = Field(None, ge=0.0, le=1.0)
    itemized_extraction: Optional[float] = Field(None, ge=0.0, le=1.0)
    overall: float = Field(..., ge=0.0, le=1.0)


# ============================================================================
# EXTRACTION RESULT SCHEMAS
# ============================================================================

class IDExtractionResult(BaseModel):
    """Extracted identity information"""
    patient_name: Optional[str] = None
    date_of_birth: Optional[str] = None
    id_numbers: List[Dict[str, Any]] = Field(default_factory=list)
    policy_details: Optional[Dict[str, Any]] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class DischargeExtractionResult(BaseModel):
    """Extracted discharge summary information"""
    patient_name: Optional[str] = None
    admission_date: Optional[str] = None
    discharge_date: Optional[str] = None
    diagnosis: List[str] = Field(default_factory=list)
    physician_name: Optional[str] = None
    physician_specialization: Optional[str] = None
    hospital_name: Optional[str] = None
    admission_reason: Optional[str] = None
    treatment_summary: Optional[str] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class ItemizedBillItem(BaseModel):
    """Single line item in bill"""
    description: str
    quantity: float
    unit_cost: float
    total: float


class ItemizedBillExtractionResult(BaseModel):
    """Extracted itemized bill information"""
    bill_date: Optional[str] = None
    bill_number: Optional[str] = None
    provider_name: Optional[str] = None
    items: List[ItemizedBillItem] = Field(default_factory=list)
    subtotal: Optional[float] = None
    taxes: Optional[float] = None
    discounts: Optional[float] = None
    total_amount: Optional[float] = None
    payment_status: Optional[str] = None
    overall_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class AggregatedExtractionResult(BaseModel):
    """Final aggregated extraction result"""
    claim_id: str
    segregation_result: Optional[Dict[str, Any]] = None
    id_data: Optional[IDExtractionResult] = None
    discharge_data: Optional[DischargeExtractionResult] = None
    itemized_data: Optional[ItemizedBillExtractionResult] = None
    confidence_scores: ExtractionConfidenceScores
    validation_errors: List[str] = Field(default_factory=list)
    validation_warnings: List[str] = Field(default_factory=list)


# ============================================================================
# RESPONSE SCHEMAS
# ============================================================================

class ProcessClaimResponse(BaseModel):
    """Response for synchronous claim processing"""
    claim_id: str
    status: str
    extraction_result: Optional[AggregatedExtractionResult] = None
    confidence_scores: ExtractionConfidenceScores
    processing_time_seconds: float
    api_calls_made: int
    tokens_used: int
    
    model_config = ConfigDict(from_attributes=True)


class ProcessClaimAsyncResponse(BaseModel):
    """Response for asynchronous claim processing"""
    job_id: str
    claim_id: str
    status: str
    poll_url: str


class JobStatusResponse(BaseModel):
    """Response for job status polling"""
    job_id: str
    claim_id: str
    status: str
    extraction_result: Optional[AggregatedExtractionResult] = None
    processing_time_seconds: Optional[float] = None
    completed_at: Optional[datetime] = None


class ErrorResponse(BaseModel):
    """Standard error response"""
    error: str
    details: Optional[str] = None
    timestamp: datetime = Field(default_factory=datetime.utcnow)


# ============================================================================
# AUDIT LOG SCHEMAS
# ============================================================================

class AuditLogEntry(BaseModel):
    """Audit log entry for display"""
    id: int
    claim_id: Optional[str]
    operation: str
    actor: Optional[str]
    status_code: Optional[int]
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class AuditLogQueryResponse(BaseModel):
    """Response for audit log query"""
    claim_id: str
    entries: List[AuditLogEntry]
    total_count: int


# ============================================================================
# MANUAL REVIEW SCHEMAS
# ============================================================================

class FlaggedField(BaseModel):
    """A field flagged for manual review"""
    field: str
    value: Optional[Any] = None
    confidence: float = Field(..., ge=0.0, le=1.0)


class ManualReviewQueueEntry(BaseModel):
    """Entry in manual review queue"""
    id: int
    claim_id: str
    flagged_fields: List[FlaggedField]
    overall_confidence: float
    status: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class ManualReviewUpdateRequest(BaseModel):
    """Request to update manual review"""
    status: str  # "approved", "rejected", "partially_corrected"
    reviewer_name: str
    reviewer_notes: Optional[str] = None
    corrected_fields: Optional[Dict[str, Any]] = None


class ManualReviewUpdateResponse(BaseModel):
    """Response for manual review update"""
    claim_id: str
    status: str
    message: str


# ============================================================================
# VALIDATION RULES SCHEMAS
# ============================================================================

class ValidationRuleResult(BaseModel):
    """Result of validation rule check"""
    rule_name: str
    passed: bool
    error_message: Optional[str] = None
    field: Optional[str] = None


class ValidationResult(BaseModel):
    """Overall validation result"""
    is_valid: bool
    errors: List[ValidationRuleResult] = Field(default_factory=list)
    warnings: List[ValidationRuleResult] = Field(default_factory=list)
    suggestions: Dict[str, str] = Field(default_factory=dict)


# ============================================================================
# BATCH PROCESSING SCHEMAS
# ============================================================================

class BatchProcessResponse(BaseModel):
    """Response for batch processing request"""
    batch_id: str
    job_count: int
    status_url: str
    estimated_completion_time_minutes: int


class BatchStatusResponse(BaseModel):
    """Response for batch status"""
    batch_id: str
    total_jobs: int
    completed_jobs: int
    failed_jobs: int
    status: str  # "processing", "completed", "failed"
    results: Optional[List[ProcessClaimResponse]] = None
