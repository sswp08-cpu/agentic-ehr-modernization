"""
Initialize and seed the SQLite fallback database.

Run this script standalone to create and populate the database.
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from agent.database import Database, SEED_DATA


async def main():
    """Initialize the database with seed data."""
    print("=" * 60)
    print("  Initializing Terminology Mappings Database")
    print("=" * 60)
    
    db = Database()
    await db.connect()
    
    print(f"Database path: {db.db_path}")
    
    # Seed the database
    count = await db.seed()
    print(f"Seeded {count} mappings")
    
    # Show sample data
    print()
    print("Sample mappings:")
    print("-" * 60)
    
    for concept, source_sys, source_code, target_sys, target_code, target_display in SEED_DATA[:5]:
        result = await db.get_mapping(concept, source_sys, source_code, target_sys)
        if result:
            print(f"  {source_sys}:{source_code} -> {target_code} ({target_display})")
    
    # Get total count
    total = await db.count_mappings()
    print()
    print(f"Total mappings in database: {total}")
    
    await db.close()
    print()
    print("Database initialized successfully!")


if __name__ == "__main__":
    asyncio.run(main())
