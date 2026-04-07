"""
API Routes
FastAPI endpoints for claim processing, job status, manual review, and audit.
"""
from fastapi import APIRouter, File, UploadFile, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from datetime import datetime
import uuid
import os
import shutil

from app.database import get_db
from app.api.schemas import (
    ProcessClaimRequest, ProcessClaimAsyncRequest, ProcessClaimResponse,
    ProcessClaimAsyncResponse, JobStatusResponse, ManualReviewQueueEntry,
    ManualReviewUpdateRequest, ManualReviewUpdateResponse, AuditLogQueryResponse,
    BatchProcessResponse, BatchStatusResponse, AuditLogEntry, ErrorResponse
)
from app.models.claim import Claim, ClaimStatus
from app.models.extraction_result import ExtractionResult
from app.models.audit_log import AuditLog
from app.models.manual_review import ManualReviewQueue, ReviewStatus
from app.worker.tasks import process_claim_task
from app.services.pdf_processor import PDFProcessor
from app.lang_graph.workflow import ClaimProcessingWorkflow
from app.lang_graph.state import WorkflowState
from app.config import settings
from app.utils.logging import get_logger
from app.utils.errors import PDFProcessingError

logger = get_logger(__name__)

router = APIRouter(prefix="/api", tags=["Claim Processing"])

# Create temp uploads directory if it doesn't exist
os.makedirs(settings.temp_file_path, exist_ok=True)


# ============================================================================
# SYNCHRONOUS PROCESSING ENDPOINT
# ============================================================================

@router.post("/process", response_model=ProcessClaimResponse, tags=["Processing"])
async def process_claim_sync(
    claim_id: str = Query(..., description="Unique claim identifier"),
    file: UploadFile = File(..., description="PDF claim document"),
    db: Session = Depends(get_db)
):
    """
    Synchronous claim processing endpoint.
    Processes PDF and returns extraction results immediately.
    
    Best for: Single documents, demo/testing, blocking operations
    Timeout: 2 minutes
    """
    
    try:
        logger.info("Sync process request", claim_id=claim_id, file_name=file.filename)
        
        # Validate file
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are accepted")
        
        # Save uploaded file temporarily
        temp_file_path = os.path.join(
            settings.temp_file_path,
            f"{claim_id}_{uuid.uuid4()}.pdf"
        )
        
        with open(temp_file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        logger.info("PDF file saved", claim_id=claim_id, file_path=temp_file_path)
        
        # Validate PDF
        is_valid, error = PDFProcessor.validate_pdf(temp_file_path)
        if not is_valid:
            os.remove(temp_file_path)
            raise HTTPException(status_code=400, detail=f"Invalid PDF: {error}")
        
        # Get PDF info
        pdf_info = PDFProcessor.get_pdf_info(temp_file_path)
        
        # Split and prepare pages
        images = PDFProcessor.split_pdf_into_pages(temp_file_path)
        prepared_pages = PDFProcessor.prepare_batch_pages(images)
        
        # Initialize state
        state = WorkflowState(
            claim_id=claim_id,
            pdf_pages=prepared_pages,
        )
        
        # Execute workflow
        import asyncio
        start_time = datetime.utcnow()
        state = await ClaimProcessingWorkflow.execute(state)
        processing_time = (datetime.utcnow() - start_time).total_seconds()
        
        # Save to database
        claim = Claim(
            claim_id=claim_id,
            file_path=temp_file_path,
            file_size_bytes=os.path.getsize(temp_file_path),
            total_pages=pdf_info["total_pages"],
            status=ClaimStatus.COMPLETED,
            processing_time_seconds=int(processing_time),
        )
        db.add(claim)
        
        extraction_result = ExtractionResult(
            claim_id=claim_id,
            segregation_result=state.segregation_result,
            segregation_confidence=state.segregation_confidence,
            id_data=state.id_data,
            id_confidence=state.id_confidence,
            discharge_data=state.discharge_data,
            discharge_confidence=state.discharge_confidence,
            itemized_bill_data=state.itemized_data,
            itemized_confidence=state.itemized_confidence,
            final_aggregation=state.final_aggregation,
            overall_confidence=state.overall_confidence,
            validation_errors=state.validation_errors,
            validation_warnings=state.validation_warnings,
            api_calls_made=state.api_calls_made,
            tokens_used=state.tokens_used,
        )
        db.add(extraction_result)
        db.commit()
        
        logger.info(
            "Sync processing complete",
            claim_id=claim_id,
            overall_confidence=state.overall_confidence,
            processing_time=processing_time
        )
        
        # Clean up temp file after processing
        # (Optional: keep for audit trail)
        
        return ProcessClaimResponse(
            claim_id=claim_id,
            status="completed",
            extraction_result=state.final_aggregation,
            confidence_scores={
                "segregation": state.segregation_confidence,
                "id_extraction": state.id_confidence,
                "discharge_extraction": state.discharge_confidence,
                "itemized_extraction": state.itemized_confidence,
                "overall": state.overall_confidence,
            },
            processing_time_seconds=processing_time,
            api_calls_made=state.api_calls_made,
            tokens_used=state.tokens_used,
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Sync processing failed", claim_id=claim_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Processing failed: {str(e)}"
        )


# ============================================================================
# ASYNCHRONOUS PROCESSING ENDPOINT
# ============================================================================

@router.post("/process-async", response_model=ProcessClaimAsyncResponse, tags=["Processing"])
async def process_claim_async(
    claim_id: str = Query(..., description="Unique claim identifier"),
    file: UploadFile = File(..., description="PDF claim document"),
    webhook_url: str = Query(None, description="Optional webhook URL for completion notification"),
    db: Session = Depends(get_db)
):
    """
    Asynchronous claim processing endpoint.
    Returns immediately with job ID. Use /api/jobs/{job_id} to poll for results.
    
    Best for: Batch processing, multiple documents, non-blocking operations
    """
    
    try:
        logger.info("Async process request", claim_id=claim_id, file_name=file.filename)
        
        # Validate file
        if not file.filename.endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are accepted")
        
        # Save uploaded file temporarily
        temp_file_path = os.path.join(
            settings.temp_file_path,
            f"{claim_id}_{uuid.uuid4()}.pdf"
        )
        
        with open(temp_file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)
        
        # Validate PDF
        is_valid, error = PDFProcessor.validate_pdf(temp_file_path)
        if not is_valid:
            os.remove(temp_file_path)
            raise HTTPException(status_code=400, detail=f"Invalid PDF: {error}")
        
        # Create claim record
        claim = Claim(
            claim_id=claim_id,
            file_path=temp_file_path,
            status=ClaimStatus.PENDING,
        )
        db.add(claim)
        db.commit()
        
        # Enqueue async task
        task = process_claim_task.delay(
            claim_id=claim_id,
            file_path=temp_file_path,
            webhook_url=webhook_url
        )
        
        # Update claim with job ID
        claim.job_id = task.id
        db.commit()
        
        logger.info(
            "Async processing task enqueued",
            claim_id=claim_id,
            job_id=task.id
        )
        
        return ProcessClaimAsyncResponse(
            job_id=task.id,
            claim_id=claim_id,
            status="pending",
            poll_url=f"/api/jobs/{task.id}",
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Async processing failed", claim_id=claim_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Request failed: {str(e)}"
        )


# ============================================================================
# JOB STATUS POLLING ENDPOINT
# ============================================================================

@router.get("/jobs/{job_id}", response_model=JobStatusResponse, tags=["Processing"])
async def get_job_status(job_id: str, db: Session = Depends(get_db)):
    """
    Check status of async processing job.
    Poll this endpoint to get results when ready.
    """
    
    from app.worker.celery_app import celery_app
    
    try:
        logger.info("Job status query", job_id=job_id)
        
        # Get task status
        task_result = celery_app.AsyncResult(job_id)
        
        # Get claim record
        claim = db.query(Claim).filter(Claim.job_id == job_id).first()
        if not claim:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Map Celery states to our status
        if task_result.state == "PENDING":
            status = "pending"
        elif task_result.state == "STARTED":
            status = "processing"
        elif task_result.state == "SUCCESS":
            status = "completed"
        elif task_result.state == "FAILURE":
            status = "failed"
        else:
            status = task_result.state.lower()
        
        # Get extraction result if completed
        extraction_data = None
        if status == "completed":
            extraction = db.query(ExtractionResult).filter(
                ExtractionResult.claim_id == claim.claim_id
            ).first()
            if extraction:
                extraction_data = extraction.final_aggregation
        
        response = JobStatusResponse(
            job_id=job_id,
            claim_id=claim.claim_id,
            status=status,
            extraction_result=extraction_data,
            processing_time_seconds=claim.processing_time_seconds,
            completed_at=claim.processing_completed_at if status == "completed" else None,
        )
        
        logger.info("Job status retrieved", job_id=job_id, status=status)
        
        return response
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to get job status", job_id=job_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail=f"Failed to retrieve job status: {str(e)}"
        )


# ============================================================================
# MANUAL REVIEW ENDPOINTS
# ============================================================================

@router.get("/review-queue", response_model=list[ManualReviewQueueEntry], tags=["Manual Review"])
async def get_review_queue(
    status: str = Query("pending", description="Filter by status: pending, approved, rejected"),
    db: Session = Depends(get_db)
):
    """
    Get claims flagged for manual review.
    Filters by review status.
    """
    
    try:
        logger.info("Review queue query", status=status)
        
        query = db.query(ManualReviewQueue)
        
        if status:
            query = query.filter(ManualReviewQueue.status == status)
        
        entries = query.order_by(ManualReviewQueue.created_at.desc()).all()
        
        return entries
    
    except Exception as e:
        logger.error("Failed to get review queue", error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve review queue"
        )


@router.post("/review/{review_id}/confirm", response_model=ManualReviewUpdateResponse, tags=["Manual Review"])
async def confirm_manual_review(
    review_id: int,
    update: ManualReviewUpdateRequest,
    db: Session = Depends(get_db)
):
    """
    Confirm or update manual review for a claim.
    """
    
    try:
        logger.info("Manual review confirmation", review_id=review_id)
        
        review = db.query(ManualReviewQueue).filter(
            ManualReviewQueue.id == review_id
        ).first()
        
        if not review:
            raise HTTPException(status_code=404, detail="Review entry not found")
        
        # Update review
        review.status = update.status
        review.reviewer_name = update.reviewer_name
        review.reviewer_notes = update.reviewer_notes
        review.corrected_fields = update.corrected_fields
        review.reviewed_at = datetime.utcnow()
        db.commit()
        
        logger.info(
            "Manual review confirmed",
            review_id=review_id,
            claim_id=review.claim_id,
            status=update.status
        )
        
        return ManualReviewUpdateResponse(
            claim_id=review.claim_id,
            status=update.status,
            message="Review updated successfully"
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to update review", review_id=review_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to update review"
        )


# ============================================================================
# AUDIT LOG ENDPOINTS
# ============================================================================

@router.get("/audit", response_model=AuditLogQueryResponse, tags=["Audit"])
async def get_audit_log(
    claim_id: str = Query(..., description="Claim ID to audit"),
    db: Session = Depends(get_db)
):
    """
    Get audit trail for a specific claim.
    """
    
    try:
        logger.info("Audit log query", claim_id=claim_id)
        
        entries = db.query(AuditLog).filter(
            AuditLog.claim_id == claim_id
        ).order_by(AuditLog.created_at.desc()).all()
        
        return AuditLogQueryResponse(
            claim_id=claim_id,
            entries=entries,
            total_count=len(entries)
        )
    
    except Exception as e:
        logger.error("Failed to get audit log", claim_id=claim_id, error=str(e))
        raise HTTPException(
            status_code=500,
            detail="Failed to retrieve audit log"
        )
