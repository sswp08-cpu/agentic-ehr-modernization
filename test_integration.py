"""
Integration test for orchestrator with agent service.

Tests the full pipeline with the terminology mapping agent.
"""

import asyncio
import os
import sys
from pathlib import Path

# Configure environment for test
os.environ["ORCHESTRATOR_MCP_SERVER_SCRIPT"] = "mcp_server.py"
os.environ["ORCHESTRATOR_MCP_SERVER_CWD"] = "."
os.environ["ORCHESTRATOR_OUTPUT_DIR"] = "./output"
os.environ["ORCHESTRATOR_HUMAN_REVIEW_TIMEOUT_SECONDS"] = "1"
os.environ["ORCHESTRATOR_AGENT_SERVICE_URL"] = "http://localhost:8000"
os.environ["ORCHESTRATOR_AGENT_SERVICE_API_KEY"] = "dev-key-123"
os.environ["ORCHESTRATOR_USE_AGENT_SERVICE"] = "true"

import structlog
import logging

# Configure logging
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


async def run_integration_test():
    """Run integration test with agent service."""
    print("=" * 60)
    print("  Integration Test: Orchestrator + Agent Service")
    print("=" * 60)
    
    # Test with 3 patients
    test_patient_ids = ["P001", "P002", "P003"]
    
    print(f"Testing with patient IDs: {test_patient_ids}")
    print()
    
    # Create initial state
    initial_state = create_initial_state(test_patient_ids)
    
    # Build the graph
    graph = create_runnable_graph()
    
    # Run the workflow
    config = {"configurable": {"thread_id": "integration-test-1"}}
    
    print("Starting migration workflow with agent service...")
    print("-" * 60)
    
    final_state = None
    try:
        async for state in graph.astream(initial_state, config):
            if isinstance(state, dict):
                for node_name, node_state in state.items():
                    if isinstance(node_state, dict):
                        current_id = node_state.get("current_patient_id", "")
                        print(f"  [{node_name}] Patient: {current_id}")
                        final_state = node_state
    except Exception as e:
        print(f"ERROR during workflow: {e}")
        import traceback
        traceback.print_exc()
        return False
    
    print("-" * 60)
    print()
    
    # Check results
    print("=" * 60)
    print("  Test Results")
    print("=" * 60)
    
    if final_state:
        audit_log = final_state.get("audit_log", [])
        print(f"Audit entries: {len(audit_log)}")
        
        output_dir = Path("./output")
        fhir_files = list(output_dir.glob("*_fhir.json"))
        
        print(f"FHIR files created: {len(fhir_files)}")
        
        # Check if agent service was used
        agent_used = any("agent" in str(e.get("action", "")).lower() for e in audit_log)
        print(f"Agent service used: {agent_used or 'Fallback used'}")
        
        print()
        print("TEST PASSED!" if fhir_files else "TEST FAILED - No FHIR files created")
        return len(fhir_files) > 0
    
    print("TEST FAILED - No final state")
    return False


if __name__ == "__main__":
    result = asyncio.run(run_integration_test())
    sys.exit(0 if result else 1)
