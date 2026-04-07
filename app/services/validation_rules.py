"""
Validation Rules Engine
Validates extracted data against business rules and format requirements.
"""
from typing import Dict, List, Any, Tuple
from datetime import datetime
import re

from app.utils.logging import get_logger

logger = get_logger(__name__)


class ValidationRulesEngine:
    """
    Business logic validation for extracted claim data.
    Checks for data quality, format correctness, and cross-field logic.
    """
    
    @staticmethod
    def validate_extraction_result(extraction_result: Dict[str, Any]) -> Tuple[bool, List[str], List[str]]:
        """
        Validate complete extraction result.
        
        Returns:
            (is_valid, errors[], warnings[])
        """
        errors = []
        warnings = []
        
        # Validate ID data
        if extraction_result.get("id_data"):
            id_errors, id_warnings = ValidationRulesEngine.validate_id_data(
                extraction_result["id_data"]
            )
            errors.extend(id_errors)
            warnings.extend(id_warnings)
        
        # Validate discharge data
        if extraction_result.get("discharge_data"):
            discharge_errors, discharge_warnings = ValidationRulesEngine.validate_discharge_data(
                extraction_result["discharge_data"]
            )
            errors.extend(discharge_errors)
            warnings.extend(discharge_warnings)
        
        # Validate itemized bill data
        if extraction_result.get("itemized_data"):
            bill_errors, bill_warnings = ValidationRulesEngine.validate_itemized_bill_data(
                extraction_result["itemized_data"]
            )
            errors.extend(bill_errors)
            warnings.extend(bill_warnings)
        
        is_valid = len(errors) == 0
        return is_valid, errors, warnings
    
    @staticmethod
    def validate_id_data(id_data: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """Validate identity data"""
        errors = []
        warnings = []
        
        # Validate date of birth
        if id_data.get("date_of_birth"):
            dob_valid, dob_error = ValidationRulesEngine.validate_date_of_birth(
                id_data["date_of_birth"]
            )
            if not dob_valid:
                errors.append(dob_error)
        
        # Validate policy ID format
        if id_data.get("policy_details", {}).get("policy_number"):
            policy_num = id_data["policy_details"]["policy_number"]
            if not re.match(r"^[A-Z0-9\-]{5,}$", policy_num):
                warnings.append(f"Unusual policy number format: {policy_num}")
        
        return errors, warnings
    
    @staticmethod
    def validate_discharge_data(discharge_data: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """Validate discharge summary data"""
        errors = []
        warnings = []
        
        # Validate admission and discharge dates
        admission_date = discharge_data.get("admission_date")
        discharge_date = discharge_data.get("discharge_date")
        
        if admission_date and discharge_date:
            try:
                adm_dt = datetime.strptime(admission_date, "%Y-%m-%d")
                dis_dt = datetime.strptime(discharge_date, "%Y-%m-%d")
                
                if dis_dt < adm_dt:
                    errors.append("Discharge date cannot be before admission date")
                
                days_admitted = (dis_dt - adm_dt).days
                if days_admitted > 365:
                    warnings.append(f"Long admission period: {days_admitted} days")
            
            except ValueError:
                warnings.append("Could not parse admission/discharge dates")
        
        # Validate diagnosis list
        if not discharge_data.get("diagnosis"):
            warnings.append("No diagnosis information extracted")
        
        return errors, warnings
    
    @staticmethod
    def validate_itemized_bill_data(bill_data: Dict[str, Any]) -> Tuple[List[str], List[str]]:
        """Validate itemized bill data"""
        errors = []
        warnings = []
        
        items = bill_data.get("items", [])
        
        # Check for items
        if not items:
            warnings.append("No items found in bill")
        
        # Validate total amount
        if items and bill_data.get("total_amount"):
            calculated_total = sum(item.get("total", 0) for item in items)
            stated_total = bill_data["total_amount"]
            
            # Allow small rounding differences (0.50)
            if abs(calculated_total - stated_total) > 0.50:
                errors.append(
                    f"Bill total mismatch: calculated {calculated_total}, "
                    f"stated {stated_total}"
                )
        
        # Validate each item
        for idx, item in enumerate(items):
            if item.get("quantity", 0) < 0:
                errors.append(f"Item {idx + 1}: Negative quantity")
            
            if item.get("unit_cost", 0) < 0:
                errors.append(f"Item {idx + 1}: Negative unit cost")
            
            # Validate calculation
            if item.get("quantity") and item.get("unit_cost"):
                expected_total = item["quantity"] * item["unit_cost"]
                actual_total = item.get("total", 0)
                if abs(expected_total - actual_total) > 0.01:
                    warnings.append(
                        f"Item {idx + 1}: Total calculation mismatch"
                    )
        
        return errors, warnings
    
    @staticmethod
    def validate_date_of_birth(dob_str: str) -> Tuple[bool, str]:
        """
        Validate date of birth.
        Must be valid date and less than 120 years old.
        """
        try:
            dob = datetime.strptime(dob_str, "%Y-%m-%d")
            
            # Check age
            today = datetime.now()
            age = today.year - dob.year - (
                (today.month, today.day) < (dob.month, dob.day)
            )
            
            if age < 0:
                return False, "Date of birth is in the future"
            
            if age > 120:
                return False, f"Age {age} is unrealistic (>120 years)"
            
            return True, ""
        
        except ValueError:
            return False, f"Invalid date of birth format: {dob_str}"
