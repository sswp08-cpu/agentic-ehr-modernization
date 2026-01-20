"""
Migration State Schema for LangGraph workflow.

Defines the TypedDict that flows through the graph nodes.
"""

from typing import TypedDict, List, Dict, Any, Optional


class MigrationState(TypedDict):
    """
    State schema for the FHIR migration workflow.
    
    This state object is passed between all nodes in the graph.
    LangGraph automatically merges updates from each node.
    """
    
    # Batch processing
    patient_ids: List[str]
    """List of all patient IDs to process in this batch."""
    
    current_index: int
    """Index of the current patient being processed (0-based)."""
    
    current_patient_id: str
    """The patient ID currently being processed."""
    
    # Data flow
    raw_data: Optional[Dict[str, Any]]
    """Raw patient data fetched from the MCP server."""
    
    mapped_fhir: Optional[Dict[str, Any]]
    """FHIR Patient resource after mapping."""
    
    # Error tracking
    validation_errors: List[str]
    """Validation errors for the current patient."""
    
    # Audit trail
    audit_log: List[Dict[str, Any]]
    """
    Full audit trail of all operations.
    
    Each entry contains:
    - timestamp: ISO format timestamp
    - node: Name of the graph node
    - action: Description of the action
    - patient_id: Current patient ID
    - success: Whether the action succeeded
    - details: Additional context (optional)
    """
    
    # Processing status
    is_complete: bool
    """Whether all patients have been processed."""


def create_initial_state(patient_ids: List[str]) -> MigrationState:
    """
    Create an initial state for processing a batch of patients.
    
    Args:
        patient_ids: List of patient IDs to process.
        
    Returns:
        Initial MigrationState ready for graph execution.
    """
    return MigrationState(
        patient_ids=patient_ids,
        current_index=0,
        current_patient_id=patient_ids[0] if patient_ids else "",
        raw_data=None,
        mapped_fhir=None,
        validation_errors=[],
        audit_log=[],
        is_complete=len(patient_ids) == 0,
    )
