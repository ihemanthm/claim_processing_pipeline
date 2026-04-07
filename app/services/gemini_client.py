"""
Gemini API Client
Wrapper for Google Gemini 2.5-Flash with vision capabilities.
Handles all LLM interactions for segregation and extraction.
"""
import google.generativeai as genai
import json
from typing import Dict, Any, Optional, List
import time

from app.config import settings
from app.utils.errors import GeminiAPIError
from app.utils.logging import get_logger

logger = get_logger(__name__)

# Configure Gemini API
genai.configure(api_key=settings.gemini_api_key)


class GeminiClient:
    """
    Client for interacting with Gemini 2.5-Flash.
    Handles vision-based document analysis, classification, and data extraction.
    """
    
    MODEL = "gemini-2.5-flash"
    
    @staticmethod
    def classify_page_vision(page_image_b64: str, 
                            page_number: int,
                            total_pages: int) -> Dict[str, Any]:
        """
        Classify a single PDF page into one of 9 document types using vision.
        
        Args:
            page_image_b64: Base64 encoded JPEG image
            page_number: Page number in document
            total_pages: Total number of pages
        
        Returns:
            {
                "page_number": int,
                "document_type": str,
                "confidence": float (0-1),
                "reasoning": str,
                "key_indicators": List[str]
            }
        """
        try:
            prompt = f"""
You are analyzing SCANNED medical insurance claim documents.
This is page {page_number} of {total_pages}.

Classify this page into ONE of these 9 document types:
1. claim_forms - Insurance claim forms, policy documents
2. cheque_or_bank_details - Bank cheques, account statements
3. identity_document - Passports, IDs, insurance cards
4. itemized_bill - Hospital bills with line items
5. discharge_summary - Medical discharge summaries, clinical notes
6. prescription - Prescriptions
7. investigation_report - Lab/pathology/radiology reports
8. cash_receipt - Payment receipts
9. other - Documents not fitting above

Analyze the visual layout and provide JSON response:
{{
  "page_number": {page_number},
  "document_type": "[one of the above]",
  "confidence": 0.0-1.0,
  "reasoning": "[brief explanation]",
  "key_indicators": ["[indicator1]", "[indicator2]"]
}}

Return ONLY the JSON object, no other text.
"""
            
            message = genai.GenerativeModel(GeminiClient.MODEL).generate_content([
                {
                    "mime_type": "image/jpeg",
                    "data": page_image_b64
                },
                prompt
            ])
            
            # Parse JSON response
            response_text = message.text.strip()
            
            # Handle potential markdown code blocks
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            result = json.loads(response_text.strip())
            
            logger.info(
                "Page classified",
                page_number=page_number,
                document_type=result.get("document_type"),
                confidence=result.get("confidence")
            )
            
            return result
        
        except json.JSONDecodeError as e:
            raise GeminiAPIError(f"Failed to parse classification response: {str(e)}")
        except Exception as e:
            raise GeminiAPIError(f"Page classification failed: {str(e)}")
    
    @staticmethod
    def extract_id_from_image(page_image_b64: str) -> Dict[str, Any]:
        """
        Extract identity information from scanned identity/insurance documents.
        
        Args:
            page_image_b64: Base64 encoded JPEG image
        
        Returns:
            {
                "patient_name": str,
                "date_of_birth": str,
                "id_numbers": [...],
                "policy_details": {...},
                "confidence": float
            }
        """
        try:
            prompt = """
Extract identity information from this SCANNED identity/insurance document.

Handle challenges:
- Varied text angles
- Partially visible fields
- Multiple ID types (passport, driver's license, insurance card)

Extract and structure (return empty string if not visible):
{
  "patient_name": "",
  "date_of_birth": "",
  "id_numbers": [
    {"type": "policy_id", "value": "", "confidence": 0.0},
    {"type": "member_id", "value": "", "confidence": 0.0},
    {"type": "passport_or_license", "value": "", "confidence": 0.0}
  ],
  "policy_details": {
    "provider": "",
    "policy_number": "",
    "validity_start_date": "",
    "validity_end_date": ""
  },
  "overall_confidence": 0.0
}

Return ONLY the JSON object.
"""
            
            message = genai.GenerativeModel(GeminiClient.MODEL).generate_content([
                {
                    "mime_type": "image/jpeg",
                    "data": page_image_b64
                },
                prompt
            ])
            
            response_text = message.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            result = json.loads(response_text.strip())
            
            logger.info("ID data extracted", confidence=result.get("overall_confidence"))
            
            return result
        
        except json.JSONDecodeError as e:
            raise GeminiAPIError(f"Failed to parse ID extraction response: {str(e)}")
        except Exception as e:
            raise GeminiAPIError(f"ID extraction failed: {str(e)}")
    
    @staticmethod
    def extract_discharge_from_image(page_image_b64: str) -> Dict[str, Any]:
        """
        Extract discharge information from scanned medical records.
        
        Args:
            page_image_b64: Base64 encoded JPEG image
        
        Returns:
            {
                "admission_date": str,
                "discharge_date": str,
                "diagnosis": List[str],
                "physician_name": str,
                ...
            }
        """
        try:
            prompt = """
Extract discharge information from this SCANNED medical record/discharge summary.

Common challenges in scanned medical records:
- Handwritten physician notes
- Medical abbreviations
- Formatted tables
- Various date formats

Extract (return empty if not visible):
{
  "patient_name": "",
  "admission_date": "",
  "discharge_date": "",
  "diagnosis": [],
  "physician_name": "",
  "physician_specialization": "",
  "hospital_name": "",
  "admission_reason": "",
  "treatment_summary": "",
  "overall_confidence": 0.0
}

Return ONLY the JSON object.
"""
            
            message = genai.GenerativeModel(GeminiClient.MODEL).generate_content([
                {
                    "mime_type": "image/jpeg",
                    "data": page_image_b64
                },
                prompt
            ])
            
            response_text = message.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            result = json.loads(response_text.strip())
            
            logger.info(
                "Discharge data extracted",
                confidence=result.get("overall_confidence")
            )
            
            return result
        
        except json.JSONDecodeError as e:
            raise GeminiAPIError(f"Failed to parse discharge extraction response: {str(e)}")
        except Exception as e:
            raise GeminiAPIError(f"Discharge extraction failed: {str(e)}")
    
    @staticmethod
    def extract_itemized_bill_from_image(page_image_b64: str) -> Dict[str, Any]:
        """
        Extract line items from scanned itemized bill/invoice.
        
        Args:
            page_image_b64: Base64 encoded JPEG image
        
        Returns:
            {
                "bill_number": str,
                "bill_date": str,
                "items": [...],
                "total_amount": float,
                ...
            }
        """
        try:
            prompt = """
Extract line items from this SCANNED itemized bill.

List all items/services visible:
{
  "bill_date": "",
  "bill_number": "",
  "provider_name": "",
  "items": [
    {"description": "", "quantity": 0, "unit_cost": 0, "total": 0}
  ],
  "subtotal": 0,
  "taxes": 0,
  "discounts": 0,
  "total_amount": 0,
  "payment_status": "",
  "overall_confidence": 0.0
}

Calculate: total_amount = sum(items[*].total) + taxes - discounts
Return ONLY the JSON object.
"""
            
            message = genai.GenerativeModel(GeminiClient.MODEL).generate_content([
                {
                    "mime_type": "image/jpeg",
                    "data": page_image_b64
                },
                prompt
            ])
            
            response_text = message.text.strip()
            if response_text.startswith("```json"):
                response_text = response_text[7:]
            if response_text.startswith("```"):
                response_text = response_text[3:]
            if response_text.endswith("```"):
                response_text = response_text[:-3]
            
            result = json.loads(response_text.strip())
            
            logger.info(
                "Bill data extracted",
                item_count=len(result.get("items", [])),
                confidence=result.get("overall_confidence")
            )
            
            return result
        
        except json.JSONDecodeError as e:
            raise GeminiAPIError(f"Failed to parse bill extraction response: {str(e)}")
        except Exception as e:
            raise GeminiAPIError(f"Bill extraction failed: {str(e)}")
