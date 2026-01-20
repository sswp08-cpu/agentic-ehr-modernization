"""
FHIR Mapping Logic.

Contains pure functions for transforming legacy EHR data to FHIR R4 format.
These functions are stateless and easily testable.
"""

from typing import Dict, Any, Optional
from datetime import datetime
import re


class MappingError(Exception):
    """Raised when mapping fails."""
    pass


def map_gender(legacy_gender: Optional[str]) -> str:
    """
    Map legacy gender code to FHIR gender.
    
    Args:
        legacy_gender: Legacy gender value (M, F, Male, Female, etc.)
        
    Returns:
        FHIR gender code (male, female, other, unknown)
    """
    if not legacy_gender:
        return "unknown"
    
    normalized = legacy_gender.strip().lower()
    
    if normalized in ("m", "male"):
        return "male"
    elif normalized in ("f", "female"):
        return "female"
    elif normalized in ("o", "other"):
        return "other"
    else:
        return "unknown"


def map_birth_date(legacy_date: Optional[str]) -> Optional[str]:
    """
    Validate and format birth date for FHIR.
    
    FHIR accepts: YYYY, YYYY-MM, or YYYY-MM-DD
    
    Args:
        legacy_date: Date string from legacy system.
        
    Returns:
        FHIR-compliant date string or None if invalid.
    """
    if not legacy_date:
        return None
    
    # Handle ISO format (from database)
    if "T" in legacy_date:
        legacy_date = legacy_date.split("T")[0]
    
    # Validate YYYY-MM-DD format
    if re.match(r"^\d{4}-\d{2}-\d{2}$", legacy_date):
        try:
            datetime.strptime(legacy_date, "%Y-%m-%d")
            return legacy_date
        except ValueError:
            return None
    
    return None


def map_patient_to_fhir(raw_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Transform legacy patient data to FHIR R4 Patient resource.
    
    Args:
        raw_data: Raw patient data from MCP server.
        
    Returns:
        FHIR Patient resource as a dictionary.
        
    Raises:
        MappingError: If required fields are missing.
    """
    if not raw_data:
        raise MappingError("No raw data provided")
    
    # Extract required fields
    patient_id = raw_data.get("patient_id")
    if not patient_id:
        raise MappingError("patient_id is required")
    
    first_name = raw_data.get("first_name", "")
    last_name = raw_data.get("last_name", "")
    
    if not first_name and not last_name:
        raise MappingError("At least one name component is required")
    
    # Build FHIR Patient resource
    fhir_patient: Dict[str, Any] = {
        "resourceType": "Patient",
        "id": patient_id,
        "meta": {
            "versionId": "1",
            "lastUpdated": datetime.utcnow().isoformat() + "Z",
        },
        "name": [
            {
                "use": "official",
                "family": last_name,
                "given": [first_name] if first_name else [],
            }
        ],
        "gender": map_gender(raw_data.get("gender")),
    }
    
    # Add birth date if valid
    birth_date = map_birth_date(raw_data.get("date_of_birth"))
    if birth_date:
        fhir_patient["birthDate"] = birth_date
    
    # Add identifier (MRN)
    mrn = raw_data.get("medical_record_number")
    if mrn:
        fhir_patient["identifier"] = [
            {
                "use": "usual",
                "type": {
                    "coding": [
                        {
                            "system": "http://terminology.hl7.org/CodeSystem/v2-0203",
                            "code": "MR",
                            "display": "Medical Record Number",
                        }
                    ]
                },
                "value": mrn,
            }
        ]
    
    return fhir_patient
