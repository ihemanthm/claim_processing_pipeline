"""
Itemized Bill Agent Node
Extracts billing information from classified itemized bill pages.
Extraction Agent #3
"""
from typing import Dict, Any
from app.lang_graph.state import WorkflowState
from app.services.gemini_client import GeminiClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def itemized_agent(state: WorkflowState) -> WorkflowState:
    """
    Itemized Bill Agent Node
    Extracts itemized billing information from bill and receipt pages.
    
    Routes from segregator: itemized_bill, cash_receipt pages
    Extracts: bill items, quantities, costs, total amount
    
    Args:
        state: Workflow state with segregation_result and pdf_pages
    
    Returns:
        Updated state with itemized_data and itemized_confidence
    """
    
    try:
        logger.info(
            "Itemized Agent started",
            claim_id=state.claim_id
        )
        
        if not state.segregation_result:
            logger.warning("No segregation result available for Itemized Agent")
            return state
        
        # Find pages classified as itemized_bill or cash_receipt
        itemized_pages = []
        for page_num, classification in state.segregation_result.items():
            doc_type = classification["document_type"]
            if doc_type in ["itemized_bill", "cash_receipt"]:
                itemized_pages.append(int(page_num))  # Convert string key to int
        
        if not itemized_pages:
            logger.info("No itemized bill pages found")
            return state
        
        logger.info(
            "Processing itemized bill pages",
            claim_id=state.claim_id,
            page_numbers=itemized_pages
        )
        
        # Extract from first itemized bill page
        itemized_page_num = itemized_pages[0]
        page_index = itemized_page_num - 1  # Convert to 0-indexed
        
        if page_index >= len(state.pdf_pages):
            logger.error("Invalid page index for itemized extraction")
            return state
        
        page_image_b64 = state.pdf_pages[page_index]
        
        # Call Gemini Vision API for extraction
        itemized_data = GeminiClient.extract_itemized_bill_from_image(page_image_b64)
        
        state.itemized_data = itemized_data
        state.itemized_confidence = itemized_data.get("overall_confidence", 0.0)
        
        state.api_calls_made += 1
        state.tokens_used += 1500
        
        logger.info(
            "Itemized bill data extracted",
            claim_id=state.claim_id,
            confidence=state.itemized_confidence,
            item_count=len(itemized_data.get("items", [])),
            total_amount=itemized_data.get("total_amount", 0)
        )
        
        # Flag low confidence fields
        if state.itemized_confidence < 0.75:
            state.validation_warnings.append(
                f"Low confidence bill extraction: {state.itemized_confidence}"
            )
        
        return state
    
    except Exception as e:
        logger.error(
            "Itemized Agent failed",
            claim_id=state.claim_id,
            error=str(e)
        )
        state.validation_errors.append(f"Itemized bill extraction failed: {str(e)}")
        return state
