"""
MCP Client Test Script for EHR Data Server.

This script tests the MCP server by calling its tools and verifying responses.
Run this after starting the Docker containers.

Usage:
    python test_client.py
"""

import asyncio
import json
import sys
from mcp import ClientSession
from mcp.client.stdio import stdio_client, StdioServerParameters


async def test_mcp_server():
    """Test the MCP server tools."""
    print("=" * 60)
    print("EHR MCP Server Test Client")
    print("=" * 60)
    
    # Connect to the MCP server via Docker
    server_params = StdioServerParameters(
        command="docker",
        args=["compose", "exec", "-T", "mcp-server", "python", "-m", "mcp_server"],
    )
    
    print("\n📡 Connecting to MCP server via Docker...")
    
    try:
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                # Initialize the session
                await session.initialize()
                print("✅ Connected to MCP server\n")
                
                # List available tools
                print("📋 Available Tools:")
                tools = await session.list_tools()
                for tool in tools.tools:
                    print(f"   - {tool.name}: {tool.description[:60]}...")
                print()
                
                # Test 1: Get patient by ID
                print("-" * 60)
                print("Test 1: get_patient_by_id('P001')")
                print("-" * 60)
                result = await session.call_tool("get_patient_by_id", {"patient_id": "P001"})
                print_result(result)
                
                # Test 2: Get non-existent patient
                print("-" * 60)
                print("Test 2: get_patient_by_id('NONEXISTENT')")
                print("-" * 60)
                result = await session.call_tool("get_patient_by_id", {"patient_id": "NONEXISTENT"})
                print_result(result)
                
                # Test 3: Search patients by name
                print("-" * 60)
                print("Test 3: search_patients('John')")
                print("-" * 60)
                result = await session.call_tool("search_patients", {"name_fragment": "John", "limit": 5})
                print_result(result)
                
                # Test 4: Search with limit
                print("-" * 60)
                print("Test 4: search_patients('Smith', limit=3)")
                print("-" * 60)
                result = await session.call_tool("search_patients", {"name_fragment": "Smith", "limit": 3})
                print_result(result)
                
                # Test 5: Validation error (invalid patient ID format)
                print("-" * 60)
                print("Test 5: get_patient_by_id('invalid;--DROP TABLE') - SQL injection attempt")
                print("-" * 60)
                result = await session.call_tool("get_patient_by_id", {"patient_id": "invalid;--DROP TABLE"})
                print_result(result)
                
                print("\n" + "=" * 60)
                print("✅ All tests completed!")
                print("=" * 60)
                
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


def print_result(result):
    """Pretty print a tool result."""
    for content in result.content:
        if hasattr(content, 'text'):
            try:
                data = json.loads(content.text)
                print(json.dumps(data, indent=2))
            except json.JSONDecodeError:
                print(content.text)
    if result.isError:
        print("⚠️  (Returned as error)")
    print()


if __name__ == "__main__":
    asyncio.run(test_mcp_server())
