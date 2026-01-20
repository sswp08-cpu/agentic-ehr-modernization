"""
Run MCP Server locally (without Docker).

This script runs the MCP server directly using Python,
connecting to an external PostgreSQL database (like Supabase).

Usage:
    1. Set your DATABASE_URL in .env
    2. Run: python run_local.py
"""

import asyncio
from mcp_server import main

if __name__ == "__main__":
    print("=" * 60)
    print("  EHR MCP Server - Local Mode")
    print("  Connecting to external PostgreSQL...")
    print("=" * 60)
    asyncio.run(main())
