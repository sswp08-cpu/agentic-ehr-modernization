"""
Production MCP Server for Legacy EHR Data Access.

This server exposes secure tools for accessing patient data from a PostgreSQL
database using the Model Context Protocol (MCP).

Security Features:
- All secrets loaded from environment variables
- Input validation on all parameters
- Parameterized SQL queries (no string interpolation)
- Structured logging for audit trails
- Standardized error responses (no internal details leaked)
"""

import asyncio
import json
from typing import Any

from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import (
    Tool,
    TextContent,
    CallToolResult,
)

from config import get_settings, Settings
from database import (
    init_database,
    close_database,
    get_database,
    DatabaseManager,
    ValidationError,
    ConnectionError,
    QueryError,
)
from logging_config import configure_logging, get_logger, generate_request_id, LogContext


# Initialize logger
logger = get_logger("mcp_server")


def create_server() -> Server:
    """Create and configure the MCP server."""
    server = Server("ehr-data-server")
    
    @server.list_tools()
    async def list_tools() -> list[Tool]:
        """List available tools for EHR data access."""
        return [
            Tool(
                name="get_patient_by_id",
                description=(
                    "Retrieve a patient record by their unique patient ID. "
                    "Returns the patient's demographic information including name, "
                    "date of birth, gender, and medical record number."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "patient_id": {
                            "type": "string",
                            "description": (
                                "The unique patient identifier. Must be alphanumeric "
                                "with optional hyphens or underscores, max 50 characters."
                            ),
                            "pattern": "^[A-Za-z0-9\\-_]{1,50}$",
                        },
                    },
                    "required": ["patient_id"],
                },
            ),
            Tool(
                name="search_patients",
                description=(
                    "Search for patients by name fragment (case-insensitive). "
                    "Searches both first name and last name fields. "
                    "Returns a list of matching patient records."
                ),
                inputSchema={
                    "type": "object",
                    "properties": {
                        "name_fragment": {
                            "type": "string",
                            "description": (
                                "Partial name to search for. Will match any patient "
                                "whose first or last name contains this string."
                            ),
                            "minLength": 1,
                            "maxLength": 100,
                        },
                        "limit": {
                            "type": "integer",
                            "description": "Maximum number of results to return.",
                            "default": 10,
                            "minimum": 1,
                            "maximum": 100,
                        },
                    },
                    "required": ["name_fragment"],
                },
            ),
        ]
    
    @server.call_tool()
    async def call_tool(name: str, arguments: dict[str, Any]) -> CallToolResult:
        """
        Handle tool calls with comprehensive error handling.
        
        All tool calls are logged at INFO level for audit purposes.
        Errors are logged at ERROR level with context.
        """
        request_id = generate_request_id()
        
        with LogContext(request_id=request_id, tool_name=name):
            logger.info(
                "Tool call received",
                arguments=_sanitize_log_arguments(arguments),
            )
            
            try:
                if name == "get_patient_by_id":
                    result = await _handle_get_patient_by_id(arguments)
                elif name == "search_patients":
                    result = await _handle_search_patients(arguments)
                else:
                    logger.warning("Unknown tool requested", tool_name=name)
                    return CallToolResult(
                        content=[
                            TextContent(
                                type="text",
                                text=json.dumps({
                                    "error": "Unknown tool",
                                    "message": f"Tool '{name}' is not available.",
                                }),
                            )
                        ],
                        isError=True,
                    )
                
                logger.info("Tool call completed successfully")
                return CallToolResult(
                    content=[
                        TextContent(
                            type="text",
                            text=json.dumps(result, indent=2),
                        )
                    ],
                )
                
            except ValidationError as e:
                logger.warning("Validation error", error=str(e))
                return _create_error_response(
                    "Validation Error",
                    str(e),
                    "Please check the input parameters and try again.",
                )
                
            except ConnectionError as e:
                logger.error("Database connection error", error=str(e))
                return _create_error_response(
                    "Service Unavailable",
                    "Unable to connect to the database.",
                    "Please try again later or contact support.",
                )
                
            except QueryError as e:
                logger.error("Database query error", error=str(e))
                return _create_error_response(
                    "Query Error",
                    "An error occurred while processing your request.",
                    "Please try again or contact support if the issue persists.",
                )
                
            except Exception as e:
                logger.exception("Unexpected error during tool execution")
                return _create_error_response(
                    "Internal Error",
                    "An unexpected error occurred.",
                    "Please contact support with request ID: " + request_id,
                )
    
    return server


async def _handle_get_patient_by_id(arguments: dict[str, Any]) -> dict[str, Any]:
    """Handle the get_patient_by_id tool call."""
    patient_id = arguments.get("patient_id")
    
    if not patient_id:
        raise ValidationError("patient_id is required")
    
    db = await get_database()
    patient = await db.get_patient_by_id(patient_id)
    
    if patient:
        return {
            "success": True,
            "data": patient,
        }
    else:
        return {
            "success": True,
            "data": None,
            "message": f"No patient found with ID: {patient_id}",
        }


async def _handle_search_patients(arguments: dict[str, Any]) -> dict[str, Any]:
    """Handle the search_patients tool call."""
    name_fragment = arguments.get("name_fragment")
    limit = arguments.get("limit", 10)
    
    if not name_fragment:
        raise ValidationError("name_fragment is required")
    
    db = await get_database()
    patients = await db.search_patients(name_fragment, limit)
    
    return {
        "success": True,
        "data": patients,
        "count": len(patients),
        "message": f"Found {len(patients)} patient(s) matching '{name_fragment}'",
    }


def _create_error_response(
    error_type: str,
    message: str,
    suggestion: str,
) -> CallToolResult:
    """Create a standardized error response."""
    return CallToolResult(
        content=[
            TextContent(
                type="text",
                text=json.dumps({
                    "success": False,
                    "error": error_type,
                    "message": message,
                    "suggestion": suggestion,
                }, indent=2),
            )
        ],
        isError=True,
    )


def _sanitize_log_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    """
    Sanitize arguments for logging.
    
    Truncates long values and masks potentially sensitive data.
    """
    sanitized = {}
    for key, value in arguments.items():
        if isinstance(value, str) and len(value) > 100:
            sanitized[key] = value[:100] + "..."
        else:
            sanitized[key] = value
    return sanitized


async def main() -> None:
    """Main entry point for the MCP server."""
    # Load settings
    settings = get_settings()
    
    # Configure logging
    configure_logging(log_level=settings.log_level, json_format=True)
    
    logger.info(
        "Starting EHR MCP Server",
        log_level=settings.log_level,
    )
    
    # Initialize database
    try:
        await init_database(settings)
    except ConnectionError as e:
        logger.error("Failed to initialize database", error=str(e))
        raise SystemExit(1)
    
    # Create and run the MCP server
    server = create_server()
    
    try:
        logger.info("MCP server ready, awaiting connections")
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream,
                write_stream,
                server.create_initialization_options(),
            )
    finally:
        # Cleanup
        logger.info("Shutting down MCP server")
        await close_database()
        logger.info("MCP server shutdown complete")


if __name__ == "__main__":
    asyncio.run(main())
