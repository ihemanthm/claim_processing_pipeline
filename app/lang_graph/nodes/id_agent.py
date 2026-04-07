"""
ID Agent Node
Extracts identity information from classified identity document pages.
Extraction Agent #1
"""
from typing import Dict, Any, List
from app.lang_graph.state import WorkflowState
from app.services.gemini_client import GeminiClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def id_agent(state: WorkflowState) -> WorkflowState:
    """
    ID Agent Node
    Extracts patient/policyholder identity information from identity document pages.
    
    Routes from segregator: identity_document pages
    Extracts: patient_name, DOB, ID numbers, policy details
    
    Args:
        state: Workflow state with segregation_result and pdf_pages
    
    Returns:
        Updated state with id_data and id_confidence
    """
    
    try:
        logger.info(
            "ID Agent started",
            claim_id=state.claim_id
        )
        
        if not state.segregation_result:
            logger.warning("No segregation result available for ID Agent")
            return state
        
        # Find pages classified as identity_document
        id_pages = []
        for page_num, classification in state.segregation_result.items():
            if classification["document_type"] == "identity_document":
                id_pages.append(int(page_num))  # Convert string key to int
        
        if not id_pages:
            logger.info("No identity document pages found")
            return state
        
        logger.info(
            "Processing ID pages",
            claim_id=state.claim_id,
            page_numbers=id_pages
        )
        
        # Extract from first identity document page (usually most complete)
        id_page_num = id_pages[0]
        page_index = id_page_num - 1  # Convert to 0-indexed
        
        if page_index >= len(state.pdf_pages):
            logger.error("Invalid page index for ID extraction")
            return state
        
        page_image_b64 = state.pdf_pages[page_index]
        
        # Call Gemini Vision API for extraction
        id_data = GeminiClient.extract_id_from_image(page_image_b64)
        
        state.id_data = id_data
        state.id_confidence = id_data.get("overall_confidence", 0.0)
        
        state.api_calls_made += 1
        state.tokens_used += 1500
        
        logger.info(
            "ID data extracted",
            claim_id=state.claim_id,
            confidence=state.id_confidence,
            patient_name=id_data.get("patient_name", "N/A")
        )
        
        # Flag low confidence fields
        if state.id_confidence < 0.75:
            state.validation_warnings.append(
                f"Low confidence ID extraction: {state.id_confidence}"
            )
        
        return state
    
    except Exception as e:
        logger.error(
            "ID Agent failed",
            claim_id=state.claim_id,
            error=str(e)
        )
        state.validation_errors.append(f"ID extraction failed: {str(e)}")
        return state
