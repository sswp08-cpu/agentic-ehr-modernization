"""
Initialize Supabase Database.

Reads the schema file and executes it against the remote Supabase database.
"""

import asyncio
import os
import asyncpg
from config import get_settings

async def init_schema():
    print("=" * 60)
    print("  Initializing Supabase Schema")
    print("=" * 60)
    
    settings = get_settings()
    print(f"Connecting to: {settings.database_url.split('@')[1]}") # Log safe part of URL
    
    try:
        # Connect strictly to run the schema
        conn = await asyncpg.connect(settings.database_url)
        
        # Read schema file
        # We'll use the one we prepared for local docker, it's compatible
        schema_path = os.path.join("init_db", "001_schema.sql")
        
        if not os.path.exists(schema_path):
            # Fallback to the supabase_setup.sql if the other one isn't found
            schema_path = "supabase_setup.sql"
            
        print(f"Reading schema from: {schema_path}")
        with open(schema_path, "r") as f:
            schema_sql = f.read()
            
        print("Executing schema...")
        await conn.execute(schema_sql)
        
        print("Schema initialized successfully!")
        
        # Verify
        count = await conn.fetchval("SELECT COUNT(*) FROM patients")
        print(f"Verified: {count} patients in database.")
        
        await conn.close()
        
    except Exception as e:
        print(f"❌ Error: {e}")
        # Print more details if it's a connection error
        if "password authentication failed" in str(e):
             print("\n⚠️  Authentication failed. Please check if the password in the connection string is correct.")

if __name__ == "__main__":
    asyncio.run(init_schema())
