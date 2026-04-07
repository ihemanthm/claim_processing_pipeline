"""LangGraph workflow state definition"""
from dataclasses import dataclass, field
from typing import Optional, Dict, List, Any


@dataclass
class WorkflowState:
    """State object for LangGraph workflow"""
    
    # Input
    claim_id: str
    pdf_pages: List[bytes] = field(default_factory=list)  # Base64 encoded images
    
    # Segregation
    segregation_result: Optional[Dict[str, Any]] = None  # {page_num: doc_type}
    segregation_confidence: float = 0.0
    
    # Extraction results
    id_data: Optional[Dict[str, Any]] = None
    id_confidence: float = 0.0
    
    discharge_data: Optional[Dict[str, Any]] = None
    discharge_confidence: float = 0.0
    
    itemized_data: Optional[Dict[str, Any]] = None
    itemized_confidence: float = 0.0
    
    # Aggregation
    final_aggregation: Optional[Dict[str, Any]] = None
    overall_confidence: float = 0.0
    
    # Validation
    validation_errors: List[str] = field(default_factory=list)
    validation_warnings: List[str] = field(default_factory=list)
    
    # Metadata
    api_calls_made: int = 0
    tokens_used: int = 0
    error_message: Optional[str] = None
