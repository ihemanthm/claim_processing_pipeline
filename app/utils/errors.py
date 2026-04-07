"""Custom exceptions and error handling"""


class ClaimProcessingException(Exception):
    """Base exception for claim processing errors"""
    def __init__(self, message: str, error_code: str = "PROCESSING_ERROR"):
        self.message = message
        self.error_code = error_code
        super().__init__(self.message)


class PDFProcessingError(ClaimProcessingException):
    """Error during PDF processing"""
    def __init__(self, message: str):
        super().__init__(message, "PDF_PROCESSING_ERROR")


class SegregationError(ClaimProcessingException):
    """Error during document segregation"""
    def __init__(self, message: str):
        super().__init__(message, "SEGREGATION_ERROR")


class ExtractionError(ClaimProcessingException):
    """Error during data extraction"""
    def __init__(self, message: str):
        super().__init__(message, "EXTRACTION_ERROR")


class GeminiAPIError(ClaimProcessingException):
    """Error when calling Gemini API"""
    def __init__(self, message: str):
        super().__init__(message, "GEMINI_API_ERROR")


class ValidationError(ClaimProcessingException):
    """Error during validation"""
    def __init__(self, message: str):
        super().__init__(message, "VALIDATION_ERROR")


class DatabaseError(ClaimProcessingException):
    """Error during database operations"""
    def __init__(self, message: str):
        super().__init__(message, "DATABASE_ERROR")
