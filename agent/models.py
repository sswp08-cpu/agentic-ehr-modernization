"""
Request and response models for the Terminology Agent.
"""

from typing import Optional
from pydantic import BaseModel, Field


class MapRequest(BaseModel):
    """Request model for the /map endpoint."""
    
    concept: str = Field(
        ...,
        description="The type of concept being mapped (e.g., 'gender', 'race')",
        examples=["gender"],
    )
    
    source_system: str = Field(
        ...,
        description="The source coding system",
        examples=["HL7v2"],
    )
    
    source_code: str = Field(
        ...,
        description="The code in the source system",
        examples=["M"],
    )
    
    source_display: Optional[str] = Field(
        default=None,
        description="Human-readable display for the source code",
        examples=["Male"],
    )
    
    target_system: str = Field(
        ...,
        description="The target coding system URI",
        examples=["http://hl7.org/fhir/administrative-gender"],
    )


class MapResponse(BaseModel):
    """Response model for successful mapping."""
    
    success: bool = Field(
        ...,
        description="Whether mapping was successful",
    )
    
    target_code: Optional[str] = Field(
        default=None,
        description="The mapped code in the target system",
        examples=["male"],
    )
    
    target_display: Optional[str] = Field(
        default=None,
        description="Human-readable display for the target code",
        examples=["Male"],
    )
    
    source: str = Field(
        ...,
        description="Source of the mapping: 'umls', 'local', or 'cache'",
        examples=["local"],
    )
    
    cached: bool = Field(
        default=False,
        description="Whether result was served from cache",
    )


class ErrorResponse(BaseModel):
    """Error response model."""
    
    success: bool = False
    error: str = Field(..., description="Error type")
    message: str = Field(..., description="Error message")


class CapabilitiesResponse(BaseModel):
    """Response for /capabilities endpoint."""
    
    service_name: str = "Terminology Mapping Agent"
    version: str = "1.0.0"
    supported_concepts: list[str] = ["gender", "race", "ethnicity", "marital_status"]
    supported_source_systems: list[str] = ["HL7v2", "HL7v3", "CDA"]
    supported_target_systems: list[str] = [
        "http://hl7.org/fhir/administrative-gender",
        "urn:oid:2.16.840.1.113883.6.238",  # CDC Race & Ethnicity
    ]


class HealthResponse(BaseModel):
    """Response for /health endpoint."""
    
    status: str = "healthy"
    database: str = "connected"
    cache_size: int = 0
