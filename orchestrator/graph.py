"""
LangGraph Workflow Construction.

Builds the StateGraph for FHIR migration with all nodes and edges.
"""

from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver

from orchestrator.state import MigrationState
from orchestrator.nodes import (
    fetch_patient_node,
    map_to_fhir_node,
    validate_fhir_node,
    human_review_node,
    save_result_node,
    increment_index_node,
    should_human_review,
    should_continue,
)


def build_migration_graph() -> StateGraph:
    """
    Build the FHIR migration workflow graph.
    
    Flow:
        fetch_patient -> map_to_fhir -> validate_fhir 
        -> (human_review if errors else save_result) 
        -> increment_index -> (loop or end)
    
    Returns:
        Compiled StateGraph ready for execution.
    """
    # Create the graph with our state schema
    workflow = StateGraph(MigrationState)
    
    # Add all nodes
    workflow.add_node("fetch_patient", fetch_patient_node)
    workflow.add_node("map_to_fhir", map_to_fhir_node)
    workflow.add_node("validate_fhir", validate_fhir_node)
    workflow.add_node("human_review", human_review_node)
    workflow.add_node("save_result", save_result_node)
    workflow.add_node("increment_index", increment_index_node)
    
    # Set entry point
    workflow.set_entry_point("fetch_patient")
    
    # Add linear edges
    workflow.add_edge("fetch_patient", "map_to_fhir")
    workflow.add_edge("map_to_fhir", "validate_fhir")
    
    # Conditional edge: validation -> human_review or save_result
    workflow.add_conditional_edges(
        "validate_fhir",
        should_human_review,
        {
            "human_review": "human_review",
            "save_result": "save_result",
        }
    )
    
    # Human review leads to save
    workflow.add_edge("human_review", "save_result")
    
    # Save leads to increment
    workflow.add_edge("save_result", "increment_index")
    
    # Conditional edge: increment -> fetch_patient (loop) or END
    workflow.add_conditional_edges(
        "increment_index",
        should_continue,
        {
            "fetch_patient": "fetch_patient",
            "end": END,
        }
    )
    
    return workflow


def create_runnable_graph(checkpointer=None):
    """
    Create a compiled, runnable graph with optional checkpointing.
    
    Args:
        checkpointer: Optional checkpointer for state persistence.
                     Uses MemorySaver by default.
    
    Returns:
        Compiled graph ready for invocation.
    """
    workflow = build_migration_graph()
    
    if checkpointer is None:
        # Default to in-memory checkpointing
        # In production, replace with Redis or PostgreSQL checkpointer
        checkpointer = MemorySaver()
    
    return workflow.compile(checkpointer=checkpointer)
