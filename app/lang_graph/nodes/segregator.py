"""
Segregator Agent Node
Classifies PDF pages into 9 document types and routes to appropriate extraction agents.
First node in the workflow.
"""
from typing import Dict, Any
from app.lang_graph.state import WorkflowState
from app.services.gemini_client import GeminiClient
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def segregator_agent(state: WorkflowState) -> WorkflowState:
    """
    Segregator Agent Node
    Analyzes each page and classifies into document types.
    
    Step 1: Take PDF pages
    Step 2: Call Gemini Vision API for each page
    Step 3: Classify into 9 document types
    Step 4: Return classification mapping
    
    Args:
        state: Current workflow state with pdf_pages
    
    Returns:
        Updated state with segregation_result and confidence
    """
    
    try:
        logger.info(
            "Segregator Agent started",
            claim_id=state.claim_id,
            total_pages=len(state.pdf_pages)
        )
        
        segregation_result = {}
        total_confidence = 0.0
        
        # Classify each page
        for page_num, page_image_b64 in enumerate(state.pdf_pages, 1):
            try:
                # Call Gemini Vision API to classify page
                classification = GeminiClient.classify_page_vision(
                    page_image_b64,
                    page_number=page_num,
                    total_pages=len(state.pdf_pages)
                )
                
                # Store classification with page number as STRING key (required by Pydantic)
                segregation_result[str(page_num)] = {
                    "document_type": classification["document_type"],
                    "confidence": classification["confidence"],
                    "reasoning": classification.get("reasoning"),
                    "key_indicators": classification.get("key_indicators", [])
                }
                
                total_confidence += classification["confidence"]
                
                logger.info(
                    "Page classified",
                    claim_id=state.claim_id,
                    page_number=page_num,
                    document_type=classification["document_type"],
                    confidence=classification["confidence"]
                )
                
                state.api_calls_made += 1
                state.tokens_used += 1500  # Approximate tokens per vision call
            
            except Exception as e:
                logger.error(
                    "Page classification failed",
                    claim_id=state.claim_id,
                    page_number=page_num,
                    error=str(e)
                )
                state.validation_errors.append(
                    f"Page {page_num}: Failed to classify - {str(e)}"
                )
        
        # Calculate average confidence
        if segregation_result:
            state.segregation_confidence = total_confidence / len(segregation_result)
        
        state.segregation_result = segregation_result
        
        logger.info(
            "Segregation complete",
            claim_id=state.claim_id,
            total_pages=len(segregation_result),
            avg_confidence=state.segregation_confidence
        )
        
        return state
    
    except Exception as e:
        logger.error(
            "Segregator agent failed",
            claim_id=state.claim_id,
            error=str(e)
        )
        state.error_message = f"Segregation failed: {str(e)}"
        state.validation_errors.append(str(e))
        return state
