"""
PDF Processing Service
Handles PDF splitting into pages and conversion to images for vision-based processing.
Optimized for scanned/image-based PDFs.
"""
import pdf2image
import PyPDF2
from PIL import Image
from io import BytesIO
import base64
from typing import List, Tuple, Optional
from pathlib import Path

from app.utils.errors import PDFProcessingError
from app.utils.logging import get_logger

logger = get_logger(__name__)


class PDFProcessor:
    """
    Service for processing PDF files.
    Converts PDF pages to images for Gemini Vision API processing.
    """
    
    @staticmethod
    def validate_pdf(file_path: str) -> Tuple[bool, Optional[str]]:
        """
        Validate if file is a valid PDF.
        Returns: (is_valid, error_message)
        """
        try:
            if not file_path.lower().endswith('.pdf'):
                return False, "File must be a PDF"
            
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                if len(reader.pages) == 0:
                    return False, "PDF has no pages"
            
            return True, None
        
        except Exception as e:
            return False, f"PDF validation error: {str(e)}"
    
    @staticmethod
    def get_pdf_info(file_path: str) -> dict:
        """
        Get basic information about the PDF.
        Returns: {total_pages, file_size_bytes, is_encrypted}
        """
        try:
            file_size = Path(file_path).stat().st_size
            
            with open(file_path, 'rb') as f:
                reader = PyPDF2.PdfReader(f)
                return {
                    "total_pages": len(reader.pages),
                    "file_size_bytes": file_size,
                    "is_encrypted": reader.is_encrypted,
                }
        except Exception as e:
            raise PDFProcessingError(f"Failed to get PDF info: {str(e)}")
    
    @staticmethod
    def split_pdf_into_pages(file_path: str, dpi: int = 150) -> List[Image.Image]:
        """
        Split PDF into individual page images.
        Uses pdf2image with Poppler for scanned/image-based PDFs.
        
        Args:
            file_path: Path to PDF file
            dpi: Resolution for image conversion (150 is default, good balance)
        
        Returns:
            List of PIL Image objects (one per page)
        """
        try:
            logger.info("Splitting PDF into pages", file_path=file_path, dpi=dpi)
            
            images = pdf2image.convert_from_path(
                file_path,
                dpi=dpi,
                fmt='jpeg'
            )
            
            logger.info(
                "Successfully split PDF",
                file_path=file_path,
                total_pages=len(images)
            )
            
            return images
        
        except Exception as e:
            raise PDFProcessingError(f"Failed to split PDF: {str(e)}")
    
    @staticmethod
    def prepare_page_for_llm(image: Image.Image) -> str:
        """
        Prepare a single page image for Gemini Vision API.
        Resizes and compresses to optimize token usage while maintaining quality.
        
        Args:
            image: PIL Image object
        
        Returns:
            Base64 encoded JPEG string ready for API
        """
        try:
            # Resize to balance quality vs token cost
            # 1728x2240 is a good middle ground for medical documents
            target_size = (1728, 2240)
            image_resized = image.resize(target_size, Image.Resampling.LANCZOS)
            
            # Convert to JPEG with high quality
            buffer = BytesIO()
            image_resized.save(buffer, format="JPEG", quality=95, optimize=True)
            
            # Encode as base64
            image_b64 = base64.b64encode(buffer.getvalue()).decode('utf-8')
            
            return image_b64
        
        except Exception as e:
            raise PDFProcessingError(f"Failed to prepare page for LLM: {str(e)}")
    
    @staticmethod
    def extract_text_from_page(image: Image.Image) -> str:
        """
        Extract text from page image.
        For scanned PDFs, this will return empty (no native text layer).
        This is a placeholder for mixed PDFs that might have text.
        
        Args:
            image: PIL Image object
        
        Returns:
            Empty string (text extraction not applicable for scanned PDFs)
        """
        # For scanned PDFs, text extraction returns empty
        # We rely 100% on vision-based extraction from Gemini
        return ""
    
    @staticmethod
    def prepare_batch_pages(images: List[Image.Image]) -> List[str]:
        """
        Prepare multiple pages as base64 images.
        
        Args:
            images: List of PIL Image objects
        
        Returns:
            List of base64 encoded JPEG strings
        """
        try:
            prepared_pages = []
            for idx, image in enumerate(images):
                try:
                    image_b64 = PDFProcessor.prepare_page_for_llm(image)
                    prepared_pages.append(image_b64)
                except Exception as e:
                    logger.warning(
                        "Failed to prepare page",
                        page_number=idx + 1,
                        error=str(e)
                    )
                    # Continue with other pages
            
            if not prepared_pages:
                raise PDFProcessingError("Failed to prepare any pages from PDF")
            
            return prepared_pages
        
        except Exception as e:
            raise PDFProcessingError(f"Batch page preparation failed: {str(e)}")
