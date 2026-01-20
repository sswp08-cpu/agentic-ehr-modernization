"""
End-to-End Test for FHIR Migration Orchestrator.

This script runs the orchestrator against the real MCP server
with real patient data from Supabase.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

# Set the correct environment for the orchestrator
os.environ["ORCHESTRATOR_MCP_SERVER_SCRIPT"] = "mcp_server.py"
os.environ["ORCHESTRATOR_MCP_SERVER_CWD"] = "."
os.environ["ORCHESTRATOR_OUTPUT_DIR"] = "./output"
os.environ["ORCHESTRATOR_HUMAN_REVIEW_TIMEOUT_SECONDS"] = "2"  # Faster for testing

import structlog
import logging

# Configure simple logging for test
structlog.configure(
    processors=[
        structlog.processors.add_log_level,
        structlog.processors.TimeStamper(fmt="%H:%M:%S"),
        structlog.dev.ConsoleRenderer(colors=False),
    ],
    wrapper_class=structlog.make_filtering_bound_logger(logging.INFO),
    context_class=dict,
    logger_factory=structlog.PrintLoggerFactory(file=sys.stderr),
)

from orchestrator.state import create_initial_state
from orchestrator.graph import create_runnable_graph


async def run_e2e_test():
    """Run end-to-end test with real patient data."""
    print("=" * 60)
    print("  End-to-End FHIR Migration Test")
    print("=" * 60)
    
    # Test patient IDs that exist in Supabase
    test_patient_ids = ["P001", "P002", "P003", "P004", "P005"]
    
    print(f"Testing with patient IDs: {test_patient_ids}")
    print()
    
    # Create initial state
    initial_state = create_initial_state(test_patient_ids)
    
    # Build the graph
    graph = create_runnable_graph()
    
    # Run the workflow
    config = {"configurable": {"thread_id": "e2e-test-1"}}
    
    print("Starting migration workflow...")
    print("-" * 60)
    
    final_state = None
    try:
        async for state in graph.astream(initial_state, config):
            if isinstance(state, dict):
                for node_name, node_state in state.items():
                    if isinstance(node_state, dict):
                        current_id = node_state.get("current_patient_id", "")
                        index = node_state.get("current_index", 0)
                        errors = node_state.get("validation_errors", [])
                        
                        status = "OK" if not errors else f"ERRORS: {len(errors)}"
                        print(f"  [{node_name}] Patient: {current_id}, Index: {index}, Status: {status}")
                        
                        final_state = node_state
    except Exception as e:
        print(f"ERROR during workflow: {e}")
        import traceback
        traceback.print_exc()
        return None
    
    print("-" * 60)
    print()
    
    # Report results
    print("=" * 60)
    print("  Test Results")
    print("=" * 60)
    
    if final_state:
        audit_log = final_state.get("audit_log", [])
        print(f"Total audit entries: {len(audit_log)}")
        
        # Check output files
        output_dir = Path("./output")
        if output_dir.exists():
            fhir_files = list(output_dir.glob("*_fhir.json"))
            review_files = list(output_dir.glob("*_needs_review.txt"))
            
            print(f"FHIR files created: {len(fhir_files)}")
            for f in fhir_files:
                print(f"  - {f.name}")
            
            if review_files:
                print(f"Review flags: {len(review_files)}")
                for f in review_files:
                    print(f"  - {f.name}")
            
            # Save audit log
            audit_file = output_dir / "audit_log.json"
            with open(audit_file, "w") as f:
                json.dump(audit_log, f, indent=2)
            print(f"Audit log saved: {audit_file}")
            
            # Show sample FHIR output
            if fhir_files:
                print()
                print("Sample FHIR output (first file):")
                print("-" * 40)
                with open(fhir_files[0]) as f:
                    sample = json.load(f)
                    print(json.dumps(sample, indent=2)[:500] + "...")
        
        print()
        print("TEST COMPLETE!")
        return True
    else:
        print("ERROR: No final state returned")
        return False


if __name__ == "__main__":
    result = asyncio.run(run_e2e_test())
    sys.exit(0 if result else 1)
