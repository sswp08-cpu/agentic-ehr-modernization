"""
LangGraph Node Implementations.

Each node is an async function that takes state and returns updates.
All nodes include error handling, logging, and audit trail updates.
"""

import asyncio
import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Any

import structlog

from orchestrator.state import MigrationState
from orchestrator.mapping import map_patient_to_fhir, MappingError
from orchestrator.mcp_client import fetch_patient, MCPClientError
from orchestrator.settings import get_settings

# Try to import fhir.resources, provide fallback if not available
try:
    from fhir.resources.patient import Patient as FHIRPatient
    FHIR_AVAILABLE = True
except ImportError:
    FHIR_AVAILABLE = False
    FHIRPatient = None


logger = structlog.get_logger("orchestrator.nodes")


def _add_audit_entry(
    state: MigrationState,
    node: str,
    action: str,
    success: bool,
    details: str = "",
) -> Dict[str, Any]:
    """Create an audit log entry."""
    return {
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "node": node,
        "action": action,
        "patient_id": state.get("current_patient_id", ""),
        "success": success,
        "details": details,
    }


async def fetch_patient_node(state: MigrationState) -> Dict[str, Any]:
    """
    Fetch patient data from the MCP server.
    
    Calls get_patient_by_id and stores result in raw_data.
    """
    patient_id = state["current_patient_id"]
    log = logger.bind(node="fetch_patient", patient_id=patient_id)
    
    log.info("Fetching patient from MCP server")
    
    try:
        raw_data = await fetch_patient(patient_id)
        
        log.info("Patient fetched successfully", raw_data_keys=list(raw_data.keys()))
        
        return {
            "raw_data": raw_data,
            "validation_errors": [],  # Reset errors for new patient
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "fetch_patient", "Fetched patient data", True)
            ],
        }
        
    except MCPClientError as e:
        log.error("MCP client error", error=str(e))
        return {
            "raw_data": None,
            "validation_errors": [f"Fetch error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "fetch_patient", "Fetch failed", False, str(e))
            ],
        }
    except Exception as e:
        log.exception("Unexpected error fetching patient")
        return {
            "raw_data": None,
            "validation_errors": [f"Unexpected fetch error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "fetch_patient", "Unexpected error", False, str(e))
            ],
        }


async def map_to_fhir_node(state: MigrationState) -> Dict[str, Any]:
    """
    Transform legacy patient data to FHIR format.
    
    Uses the Terminology Mapping Agent service for code mappings (gender, etc.)
    with fallback to local mapping logic.
    """
    patient_id = state["current_patient_id"]
    log = logger.bind(node="map_to_fhir", patient_id=patient_id)
    
    raw_data = state.get("raw_data")
    settings = get_settings()
    
    if not raw_data:
        log.warning("No raw data to map")
        return {
            "mapped_fhir": None,
            "validation_errors": state["validation_errors"] + ["No raw data to map"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "map_to_fhir", "Skipped - no data", False)
            ],
        }
    
    log.info("Mapping legacy data to FHIR", use_agent=settings.use_agent_service)
    
    try:
        # If agent service is enabled, use it for gender mapping
        mapped_gender = None
        if settings.use_agent_service and raw_data.get("gender"):
            from orchestrator.agent_client import map_gender, AgentClientError
            try:
                gender_result = await map_gender(raw_data.get("gender", ""))
                if gender_result.get("success"):
                    mapped_gender = gender_result.get("target_code")
                    log.info("Gender mapped via agent service", 
                            source=raw_data.get("gender"), 
                            target=mapped_gender,
                            mapping_source=gender_result.get("source"))
            except AgentClientError as e:
                log.warning("Agent service failed, using local mapping", error=str(e))
        
        # Use local mapping (with optional gender override from agent)
        fhir_patient = map_patient_to_fhir(raw_data)
        
        # Override gender if agent service provided a mapping
        if mapped_gender:
            fhir_patient["gender"] = mapped_gender
        
        log.info("Mapping successful", fhir_resource_type=fhir_patient.get("resourceType"))
        
        return {
            "mapped_fhir": fhir_patient,
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "map_to_fhir", "Mapped to FHIR", True)
            ],
        }
        
    except MappingError as e:
        log.error("Mapping error", error=str(e))
        return {
            "mapped_fhir": None,
            "validation_errors": state["validation_errors"] + [f"Mapping error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "map_to_fhir", "Mapping failed", False, str(e))
            ],
        }
    except Exception as e:
        log.exception("Unexpected mapping error")
        return {
            "mapped_fhir": None,
            "validation_errors": state["validation_errors"] + [f"Unexpected mapping error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "map_to_fhir", "Unexpected error", False, str(e))
            ],
        }


async def validate_fhir_node(state: MigrationState) -> Dict[str, Any]:
    """
    Validate the FHIR Patient resource using fhir.resources.
    
    Uses pydantic-based FHIR validation to ensure structure is correct.
    """
    patient_id = state["current_patient_id"]
    log = logger.bind(node="validate_fhir", patient_id=patient_id)
    
    mapped_fhir = state.get("mapped_fhir")
    
    if not mapped_fhir:
        log.warning("No FHIR data to validate")
        return {
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "validate_fhir", "Skipped - no data", False)
            ],
        }
    
    log.info("Validating FHIR resource")
    
    if not FHIR_AVAILABLE:
        log.warning("fhir.resources not available, skipping validation")
        return {
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "validate_fhir", "Skipped - library not available", True)
            ],
        }
    
    try:
        # Validate by parsing with fhir.resources
        validated = FHIRPatient.model_validate(mapped_fhir)
        validated_dict = validated.model_dump(exclude_none=True)
        
        log.info("FHIR validation passed")
        
        return {
            "mapped_fhir": validated_dict,
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "validate_fhir", "Validation passed", True)
            ],
        }
        
    except Exception as e:
        log.error("FHIR validation failed", error=str(e))
        return {
            "validation_errors": state["validation_errors"] + [f"FHIR validation error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "validate_fhir", "Validation failed", False, str(e))
            ],
        }


async def human_review_node(state: MigrationState) -> Dict[str, Any]:
    """
    Simulate human review for patients with validation errors.
    
    In production, this would pause and wait for manual intervention.
    For MVP, we auto-resume after a timeout.
    """
    patient_id = state["current_patient_id"]
    log = logger.bind(node="human_review", patient_id=patient_id)
    
    settings = get_settings()
    errors = state.get("validation_errors", [])
    
    log.warning(
        "Human review required",
        error_count=len(errors),
        errors=errors[:3],  # Log first 3 errors
    )
    
    # Write review flag file
    output_dir = settings.get_output_path()
    flag_file = output_dir / f"{patient_id}_needs_review.txt"
    
    try:
        with open(flag_file, "w") as f:
            f.write(f"Patient {patient_id} requires human review\n")
            f.write(f"Timestamp: {datetime.utcnow().isoformat()}Z\n")
            f.write(f"Errors:\n")
            for error in errors:
                f.write(f"  - {error}\n")
        
        log.info("Review flag file created", path=str(flag_file))
        
    except Exception as e:
        log.error("Failed to write flag file", error=str(e))
    
    # Simulate review delay
    log.info("Simulating human review delay", seconds=settings.human_review_timeout_seconds)
    await asyncio.sleep(settings.human_review_timeout_seconds)
    
    log.info("Human review completed (auto-resumed)")
    
    return {
        "audit_log": state["audit_log"] + [
            _add_audit_entry(
                state, 
                "human_review", 
                f"Human review - auto-resumed after {settings.human_review_timeout_seconds}s",
                True,
                f"Errors: {len(errors)}"
            )
        ],
    }


async def save_result_node(state: MigrationState) -> Dict[str, Any]:
    """
    Save the FHIR Patient resource to a JSON file.
    
    Writes to ./output/{patient_id}_fhir.json
    """
    patient_id = state["current_patient_id"]
    log = logger.bind(node="save_result", patient_id=patient_id)
    
    settings = get_settings()
    mapped_fhir = state.get("mapped_fhir")
    
    if not mapped_fhir:
        log.warning("No FHIR data to save")
        return {
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "save_result", "Skipped - no data", False)
            ],
        }
    
    output_dir = settings.get_output_path()
    output_file = output_dir / f"{patient_id}_fhir.json"
    
    try:
        with open(output_file, "w") as f:
            json.dump(mapped_fhir, f, indent=2, default=str)
        
        log.info("FHIR resource saved", path=str(output_file))
        
        return {
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "save_result", f"Saved to {output_file.name}", True)
            ],
        }
        
    except Exception as e:
        log.error("Failed to save FHIR resource", error=str(e))
        return {
            "validation_errors": state["validation_errors"] + [f"Save error: {str(e)}"],
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "save_result", "Save failed", False, str(e))
            ],
        }


async def increment_index_node(state: MigrationState) -> Dict[str, Any]:
    """
    Move to the next patient in the batch.
    
    Updates current_index and current_patient_id, or marks complete.
    """
    log = logger.bind(node="increment_index")
    
    current_index = state["current_index"]
    patient_ids = state["patient_ids"]
    next_index = current_index + 1
    
    if next_index >= len(patient_ids):
        log.info("All patients processed", total=len(patient_ids))
        return {
            "current_index": next_index,
            "is_complete": True,
            "audit_log": state["audit_log"] + [
                _add_audit_entry(state, "increment_index", "Batch complete", True)
            ],
        }
    
    next_patient_id = patient_ids[next_index]
    log.info("Moving to next patient", index=next_index, patient_id=next_patient_id)
    
    return {
        "current_index": next_index,
        "current_patient_id": next_patient_id,
        "raw_data": None,
        "mapped_fhir": None,
        "validation_errors": [],
        "audit_log": state["audit_log"] + [
            _add_audit_entry(
                state, 
                "increment_index", 
                f"Moving to patient {next_patient_id}", 
                True
            )
        ],
    }


def should_human_review(state: MigrationState) -> str:
    """
    Conditional edge function to check if human review is needed.
    
    Returns:
        "human_review" if there are validation errors, "save_result" otherwise.
    """
    errors = state.get("validation_errors", [])
    if len(errors) > 0:
        return "human_review"
    return "save_result"


def should_continue(state: MigrationState) -> str:
    """
    Conditional edge function to check if more patients remain.
    
    Returns:
        "fetch_patient" if more patients, "end" if complete.
    """
    if state.get("is_complete", False):
        return "end"
    return "fetch_patient"
