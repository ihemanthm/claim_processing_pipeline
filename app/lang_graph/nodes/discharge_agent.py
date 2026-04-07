"""
Discharge Summary Agent Node
Extracts medical discharge information from classified pages.
Extraction Agent #2
"""
from typing import Dict, Any
from app.lang_graph.state import WorkflowState
from app.services.gemini_client import GeminiClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def discharge_agent(state: WorkflowState) -> WorkflowState:
    """
    Discharge Agent Node
    Extracts discharge summary and medical information from discharge summary pages.
    
    Routes from segregator: discharge_summary, investigation_report pages
    Extracts: admission/discharge dates, diagnosis, physician, hospital info
    
    Args:
        state: Workflow state with segregation_result and pdf_pages
    
    Returns:
        Updated state with discharge_data and discharge_confidence
    """
    
    try:
        logger.info(
            "Discharge Agent started",
            claim_id=state.claim_id
        )
        
        if not state.segregation_result:
            logger.warning("No segregation result available for Discharge Agent")
            return state
        
        # Find pages classified as discharge_summary or investigation_report
        discharge_pages = []
        for page_num, classification in state.segregation_result.items():
            doc_type = classification["document_type"]
            if doc_type in ["discharge_summary", "investigation_report"]:
                discharge_pages.append(int(page_num))  # Convert string key to int
        
        if not discharge_pages:
            logger.info("No discharge summary pages found")
            return state
        
        logger.info(
            "Processing discharge pages",
            claim_id=state.claim_id,
            page_numbers=discharge_pages
        )
        
        # Extract from first discharge page
        discharge_page_num = discharge_pages[0]
        page_index = discharge_page_num - 1  # Convert to 0-indexed
        
        if page_index >= len(state.pdf_pages):
            logger.error("Invalid page index for discharge extraction")
            return state
        
        page_image_b64 = state.pdf_pages[page_index]
        
        # Call Gemini Vision API for extraction
        discharge_data = GeminiClient.extract_discharge_from_image(page_image_b64)
        
        state.discharge_data = discharge_data
        state.discharge_confidence = discharge_data.get("overall_confidence", 0.0)
        
        state.api_calls_made += 1
        state.tokens_used += 1500
        
        logger.info(
            "Discharge data extracted",
            claim_id=state.claim_id,
            confidence=state.discharge_confidence,
            admission_date=discharge_data.get("admission_date", "N/A"),
            discharge_date=discharge_data.get("discharge_date", "N/A")
        )
        
        # Flag low confidence fields
        if state.discharge_confidence < 0.75:
            state.validation_warnings.append(
                f"Low confidence discharge extraction: {state.discharge_confidence}"
            )
        
        return state
    
    except Exception as e:
        logger.error(
            "Discharge Agent failed",
            claim_id=state.claim_id,
            error=str(e)
        )
        state.validation_errors.append(f"Discharge extraction failed: {str(e)}")
        return state
