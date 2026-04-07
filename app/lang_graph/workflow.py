"""
LangGraph Workflow
Orchestrates the complete claim processing pipeline.
Defines the DAG: Segregator → (ID, Discharge, Itemized agents in parallel) → Aggregator
"""
from app.lang_graph.state import WorkflowState
from app.lang_graph.nodes.segregator import segregator_agent
from app.lang_graph.nodes.id_agent import id_agent
from app.lang_graph.nodes.discharge_agent import discharge_agent
from app.lang_graph.nodes.itemized_agent import itemized_agent
from app.lang_graph.nodes.aggregator import aggregator
from app.utils.logging import get_logger
import asyncio

logger = get_logger(__name__)


class ClaimProcessingWorkflow:
    """
    Main workflow orchestrator for claim processing.
    
    Flow:
    1. Segregator Agent: Classify all pages into 9 document types
    2. Parallel Extraction:
       - ID Agent: Extract identity information
       - Discharge Agent: Extract discharge summary
       - Itemized Agent: Extract bill items
    3. Aggregator: Merge all results, validate, return final output
    """
    
    @staticmethod
    async def execute(state: WorkflowState) -> WorkflowState:
        """
        Execute the complete workflow.
        
        Args:
            state: Initial workflow state with claim_id and pdf_pages
        
        Returns:
            Final state with all extracted data and aggregation
        """
        
        try:
            logger.info(
                "Workflow start",
                claim_id=state.claim_id,
                total_pages=len(state.pdf_pages)
            )
            
            # Step 1: Segregator Agent
            logger.info("Workflow: Step 1 - Segregator Agent", claim_id=state.claim_id)
            state = await segregator_agent(state)
            
            if state.error_message:
                logger.error(
                    "Workflow failed at segregator",
                    claim_id=state.claim_id,
                    error=state.error_message
                )
                return state
            
            # Step 2: Parallel Extraction Agents
            logger.info("Workflow: Step 2 - Parallel Extraction Agents", claim_id=state.claim_id)
            
            # Run all three extraction agents in parallel
            id_task = id_agent(state)
            discharge_task = discharge_agent(state)
            itemized_task = itemized_agent(state)
            
            # Await all tasks
            id_state = await id_task
            discharge_state = await discharge_task
            itemized_state = await itemized_task
            
            # Merge results from parallel tasks
            state.id_data = id_state.id_data
            state.id_confidence = id_state.id_confidence
            state.discharge_data = discharge_state.discharge_data
            state.discharge_confidence = discharge_state.discharge_confidence
            state.itemized_data = itemized_state.itemized_data
            state.itemized_confidence = itemized_state.itemized_confidence
            
            # Accumulate metadata (include segregator calls already in state)
            state.api_calls_made += (
                id_state.api_calls_made + 
                discharge_state.api_calls_made + 
                itemized_state.api_calls_made
            )
            state.tokens_used += (
                id_state.tokens_used + 
                discharge_state.tokens_used + 
                itemized_state.tokens_used
            )
            
            # Merge errors/warnings
            state.validation_errors.extend(id_state.validation_errors)
            state.validation_errors.extend(discharge_state.validation_errors)
            state.validation_errors.extend(itemized_state.validation_errors)
            state.validation_warnings.extend(id_state.validation_warnings)
            state.validation_warnings.extend(discharge_state.validation_warnings)
            state.validation_warnings.extend(itemized_state.validation_warnings)
            
            # Step 3: Aggregator
            logger.info("Workflow: Step 3 - Aggregator", claim_id=state.claim_id)
            state = await aggregator(state)
            
            if state.error_message:
                logger.error(
                    "Workflow failed at aggregator",
                    claim_id=state.claim_id,
                    error=state.error_message
                )
                return state
            
            logger.info(
                "Workflow complete",
                claim_id=state.claim_id,
                overall_confidence=state.overall_confidence,
                api_calls=state.api_calls_made,
                tokens_used=state.tokens_used
            )
            
            return state
        
        except Exception as e:
            logger.error(
                "Workflow execution failed",
                claim_id=state.claim_id,
                error=str(e)
            )
            state.error_message = f"Workflow failed: {str(e)}"
            return state
