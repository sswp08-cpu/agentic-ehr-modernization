"""
FHIR Migration Orchestrator - Main Entry Point.

Runs the LangGraph workflow to migrate patient data to FHIR.
"""

import asyncio
import json
import sys
from pathlib import Path

import structlog

from orchestrator.settings import get_settings
from orchestrator.state import create_initial_state
from orchestrator.graph import create_runnable_graph


def configure_logging(log_level: str = "INFO") -> None:
    """Configure structured logging."""
    structlog.configure(
        processors=[
            structlog.contextvars.merge_contextvars,
            structlog.processors.add_log_level,
            structlog.processors.TimeStamper(fmt="iso"),
            structlog.processors.StackInfoRenderer(),
            structlog.processors.format_exc_info,
            structlog.processors.JSONRenderer(),
        ],
        wrapper_class=structlog.make_filtering_bound_logger(
            getattr(structlog, log_level.upper(), structlog.INFO)
        ),
        context_class=dict,
        logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
        cache_logger_on_first_use=True,
    )


async def run_migration(patient_ids: list[str]) -> dict:
    """
    Run the FHIR migration workflow for a batch of patients.
    
    Args:
        patient_ids: List of patient IDs to process.
        
    Returns:
        Final state after processing all patients.
    """
    logger = structlog.get_logger("orchestrator.main")
    settings = get_settings()
    
    logger.info(
        "Starting FHIR migration",
        patient_count=len(patient_ids),
        output_dir=settings.output_dir,
    )
    
    # Create initial state
    initial_state = create_initial_state(patient_ids)
    
    # Build the graph
    graph = create_runnable_graph()
    
    # Run the workflow
    config = {"configurable": {"thread_id": "migration-1"}}
    
    final_state = None
    async for state in graph.astream(initial_state, config):
        # Log progress
        if isinstance(state, dict):
            for node_name, node_state in state.items():
                if isinstance(node_state, dict):
                    current_id = node_state.get("current_patient_id", "")
                    index = node_state.get("current_index", 0)
                    logger.debug(
                        "Node completed",
                        node=node_name,
                        patient_id=current_id,
                        index=index,
                    )
                    final_state = node_state
    
    logger.info(
        "Migration complete",
        total_patients=len(patient_ids),
        audit_entries=len(final_state.get("audit_log", [])) if final_state else 0,
    )
    
    return final_state or {}


async def main():
    """Main entry point."""
    settings = get_settings()
    configure_logging(settings.log_level)
    
    logger = structlog.get_logger("orchestrator.main")
    
    print("=" * 60)
    print("  FHIR Migration Orchestrator")
    print("=" * 60)
    
    # Default test patient IDs
    # In production, these would come from command line args or a queue
    test_patient_ids = ["P001", "P002", "P003"]
    
    # Check for command line args
    if len(sys.argv) > 1:
        test_patient_ids = sys.argv[1:]
        print(f"Processing patient IDs from args: {test_patient_ids}")
    else:
        print(f"Processing default test patients: {test_patient_ids}")
    
    print()
    
    try:
        final_state = await run_migration(test_patient_ids)
        
        # Print summary
        print()
        print("=" * 60)
        print("  Migration Summary")
        print("=" * 60)
        print(f"Patients processed: {len(test_patient_ids)}")
        print(f"Audit log entries: {len(final_state.get('audit_log', []))}")
        
        # Check output directory
        output_dir = settings.get_output_path()
        fhir_files = list(output_dir.glob("*_fhir.json"))
        review_files = list(output_dir.glob("*_needs_review.txt"))
        
        print(f"FHIR files created: {len(fhir_files)}")
        print(f"Review flags created: {len(review_files)}")
        print(f"Output directory: {output_dir.absolute()}")
        
        # Save audit log
        audit_file = output_dir / "audit_log.json"
        with open(audit_file, "w") as f:
            json.dump(final_state.get("audit_log", []), f, indent=2)
        print(f"Audit log saved: {audit_file}")
        
    except Exception as e:
        logger.exception("Migration failed")
        print(f"ERROR: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
