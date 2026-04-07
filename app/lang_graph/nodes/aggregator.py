"""
Aggregator Node
Merges results from all extraction agents into final output.
Final node in the workflow.
"""
from typing import Dict, Any
from app.lang_graph.state import WorkflowState
from app.services.validation_rules import ValidationRulesEngine
from app.utils.logging import get_logger

logger = get_logger(__name__)


async def aggregator(state: WorkflowState) -> WorkflowState:
    """
    Aggregator Node
    Final node - combines all extracted data into a unified result.
    
    Step 1: Merge all extracted data (id, discharge, itemized)
    Step 2: Apply validation rules
    Step 3: Calculate overall confidence
    Step 4: Flag for manual review if needed
    
    Args:
        state: Workflow state with all extracted data
    
    Returns:
        Updated state with final_aggregation
    """
    
    try:
        logger.info(
            "Aggregator started",
            claim_id=state.claim_id
        )
        
        # Build final aggregation
        final_aggregation = {
            "claim_id": state.claim_id,
            "segregation_result": state.segregation_result,
            "id_data": state.id_data,
            "discharge_data": state.discharge_data,
            "itemized_data": state.itemized_data,
        }
        
        # Calculate overall confidence (weighted average)
        confidence_scores = {
            "segregation": state.segregation_confidence,
            "id_extraction": state.id_confidence,
            "discharge_extraction": state.discharge_confidence,
            "itemized_extraction": state.itemized_confidence,
        }
        
        # Count non-zero confidences
        non_zero_scores = [
            score for score in confidence_scores.values() 
            if score > 0
        ]
        
        if non_zero_scores:
            state.overall_confidence = sum(non_zero_scores) / len(non_zero_scores)
        else:
            state.overall_confidence = 0.0
        
        # Add overall to confidence_scores (required by schema)
        confidence_scores["overall"] = state.overall_confidence
        
        final_aggregation["confidence_scores"] = confidence_scores
        final_aggregation["overall_confidence"] = state.overall_confidence
        
        # Apply validation rules
        is_valid, errors, warnings = ValidationRulesEngine.validate_extraction_result(
            final_aggregation
        )
        
        state.validation_errors.extend(errors)
        state.validation_warnings.extend(warnings)
        final_aggregation["validation_errors"] = errors
        final_aggregation["validation_warnings"] = warnings
        final_aggregation["is_valid"] = is_valid
        
        state.final_aggregation = final_aggregation
        
        logger.info(
            "Aggregation complete",
            claim_id=state.claim_id,
            overall_confidence=state.overall_confidence,
            is_valid=is_valid,
            validation_errors=len(errors),
            validation_warnings=len(warnings),
            api_calls=state.api_calls_made,
            tokens_used=state.tokens_used
        )
        
        return state
    
    except Exception as e:
        logger.error(
            "Aggregator failed",
            claim_id=state.claim_id,
            error=str(e)
        )
        state.error_message = f"Aggregation failed: {str(e)}"
        state.validation_errors.append(str(e))
        return state
