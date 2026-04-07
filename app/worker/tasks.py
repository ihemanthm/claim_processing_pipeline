"""
Celery Tasks
Background tasks for async claim processing.
"""
from celery import Task
from sqlalchemy.orm import Session
import time
from datetime import datetime

from app.worker.celery_app import celery_app
from app.database import SessionLocal
from app.models.claim import Claim, ClaimStatus
from app.models.extraction_result import ExtractionResult
from app.models.manual_review import ManualReviewQueue, ReviewStatus
from app.lang_graph.workflow import ClaimProcessingWorkflow
from app.lang_graph.state import WorkflowState
from app.services.pdf_processor import PDFProcessor
from app.services.webhook_manager import WebhookManager
from app.config import settings
from app.utils.logging import get_logger

logger = get_logger(__name__)


class CallbackTask(Task):
    """Task base class with callbacks"""
    
    def on_success(self, retval, task_id, args, kwargs):
        """Success callback"""
        logger.info("Task succeeded", task_id=task_id)
    
    def on_failure(self, exc, task_id, args, kwargs, einfo):
        """Failure callback"""
        logger.error("Task failed", task_id=task_id, error=str(exc))


@celery_app.task(
    base=CallbackTask,
    bind=True,
    max_retries=3,
    default_retry_delay=60,
)
def process_claim_task(self, claim_id: str, file_path: str, webhook_url: str = None):
    """
    Async task to process a claim.
    
    Args:
        claim_id: Claim identifier
        file_path: Path to uploaded PDF file
        webhook_url: Optional webhook URL for completion notification
    
    Returns:
        Result dict with extraction data
    """
    
    db = SessionLocal()
    claim = None
    
    try:
        logger.info(
            "Processing claim task started",
            claim_id=claim_id,
            task_id=self.request.id
        )
        
        # Update claim status
        claim = db.query(Claim).filter(Claim.claim_id == claim_id).first()
        if not claim:
            # Create claim record
            claim = Claim(
                claim_id=claim_id,
                file_path=file_path,
                status=ClaimStatus.PROCESSING,
                job_id=self.request.id,
            )
            db.add(claim)
            db.commit()
        else:
            claim.status = ClaimStatus.PROCESSING
            claim.job_id = self.request.id
            claim.processing_started_at = datetime.utcnow()
            db.commit()
        
        # Validate PDF
        is_valid, error = PDFProcessor.validate_pdf(file_path)
        if not is_valid:
            raise Exception(f"PDF validation failed: {error}")
        
        # Get PDF info
        pdf_info = PDFProcessor.get_pdf_info(file_path)
        claim.total_pages = pdf_info["total_pages"]
        claim.file_size_bytes = pdf_info["file_size_bytes"]
        db.commit()
        
        # Split PDF into pages
        images = PDFProcessor.split_pdf_into_pages(file_path)
        logger.info("PDF split into pages", claim_id=claim_id, pages=len(images))
        
        # Prepare pages for LLM
        prepared_pages = PDFProcessor.prepare_batch_pages(images)
        logger.info("Pages prepared for LLM", claim_id=claim_id, pages=len(prepared_pages))
        
        # Initialize workflow state
        state = WorkflowState(
            claim_id=claim_id,
            pdf_pages=prepared_pages,
        )
        
        # Execute workflow
        start_time = time.time()
        import asyncio
        state = asyncio.run(ClaimProcessingWorkflow.execute(state))
        processing_time = time.time() - start_time
        
        logger.info(
            "Workflow execution complete",
            claim_id=claim_id,
            processing_time=processing_time,
            overall_confidence=state.overall_confidence
        )
        
        # Save extraction results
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
        
        # Update claim status
        claim.status = ClaimStatus.COMPLETED
        claim.processing_completed_at = datetime.utcnow()
        claim.processing_time_seconds = int(processing_time)
        db.commit()
        
        # Flag for manual review if confidence is low
        if state.overall_confidence < settings.confidence_threshold_manual_review:
            flagged_fields = []
            
            # Collect low-confidence fields
            if state.id_confidence < 0.75 and state.id_data:
                flagged_fields.append({
                    "field": "id_data",
                    "confidence": state.id_confidence,
                })
            
            if state.discharge_confidence < 0.75 and state.discharge_data:
                flagged_fields.append({
                    "field": "discharge_data",
                    "confidence": state.discharge_confidence,
                })
            
            if state.itemized_confidence < 0.75 and state.itemized_data:
                flagged_fields.append({
                    "field": "itemized_data",
                    "confidence": state.itemized_confidence,
                })
            
            if flagged_fields:
                review_queue = ManualReviewQueue(
                    claim_id=claim_id,
                    flagged_fields=flagged_fields,
                    overall_confidence=state.overall_confidence,
                    status=ReviewStatus.PENDING,
                )
                db.add(review_queue)
                db.commit()
        
        logger.info(
            "Claim processing task completed",
            claim_id=claim_id,
            overall_confidence=state.overall_confidence,
            validation_errors=len(state.validation_errors)
        )
        
        # Send webhook notification if provided
        if webhook_url:
            import asyncio
            asyncio.run(WebhookManager.notify_completion(
                claim_id=claim_id,
                job_id=self.request.id,
                status="completed",
                webhook_url=webhook_url,
                extraction_result=state.final_aggregation
            ))
        
        return {
            "claim_id": claim_id,
            "status": "completed",
            "overall_confidence": state.overall_confidence,
            "processing_time": processing_time,
        }
    
    except Exception as exc:
        logger.error(
            "Claim processing task failed",
            claim_id=claim_id,
            error=str(exc)
        )
        
        # Update claim status
        if claim:
            claim.status = ClaimStatus.FAILED
            claim.error_message = str(exc)
            claim.processing_completed_at = datetime.utcnow()
            db.commit()
        
        # Retry with exponential backoff
        raise self.retry(exc=exc, countdown=2 ** self.request.retries)
    
    finally:
        db.close()


# Import asyncio for workflow execution
import asyncio
