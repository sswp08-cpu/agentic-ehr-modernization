"""
SQLite fallback database for terminology mappings.
"""

import aiosqlite
from typing import Optional, Dict, Any
from pathlib import Path

from agent.settings import get_settings
from agent.logging_config import get_logger
from agent import metrics

logger = get_logger("database")


SCHEMA = """
CREATE TABLE IF NOT EXISTS mappings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    concept TEXT NOT NULL,
    source_system TEXT NOT NULL,
    source_code TEXT NOT NULL,
    target_system TEXT NOT NULL,
    target_code TEXT NOT NULL,
    target_display TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(concept, source_system, source_code, target_system)
);

CREATE INDEX IF NOT EXISTS idx_mappings_lookup 
ON mappings(concept, source_system, source_code, target_system);
"""


SEED_DATA = [
    # Gender mappings: HL7v2 -> FHIR
    ("gender", "HL7v2", "M", "http://hl7.org/fhir/administrative-gender", "male", "Male"),
    ("gender", "HL7v2", "F", "http://hl7.org/fhir/administrative-gender", "female", "Female"),
    ("gender", "HL7v2", "O", "http://hl7.org/fhir/administrative-gender", "other", "Other"),
    ("gender", "HL7v2", "U", "http://hl7.org/fhir/administrative-gender", "unknown", "Unknown"),
    ("gender", "HL7v2", "A", "http://hl7.org/fhir/administrative-gender", "other", "Ambiguous"),
    ("gender", "HL7v2", "N", "http://hl7.org/fhir/administrative-gender", "other", "Not applicable"),
    
    # Marital status mappings: HL7v2 -> FHIR
    ("marital_status", "HL7v2", "A", "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus", "A", "Annulled"),
    ("marital_status", "HL7v2", "D", "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus", "D", "Divorced"),
    ("marital_status", "HL7v2", "M", "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus", "M", "Married"),
    ("marital_status", "HL7v2", "S", "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus", "S", "Never Married"),
    ("marital_status", "HL7v2", "W", "http://terminology.hl7.org/CodeSystem/v3-MaritalStatus", "W", "Widowed"),
]


class Database:
    """Async SQLite database for fallback mappings."""
    
    def __init__(self):
        self.settings = get_settings()
        self.db_path = self.settings.sqlite_path
        self._connection: Optional[aiosqlite.Connection] = None
    
    async def connect(self) -> None:
        """Initialize the database connection."""
        logger.info("Connecting to SQLite database", path=self.db_path)
        
        # Ensure directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        
        self._connection = await aiosqlite.connect(self.db_path)
        self._connection.row_factory = aiosqlite.Row
        
        # Create schema
        await self._connection.executescript(SCHEMA)
        await self._connection.commit()
        
        logger.info("Database connected and schema created")
    
    async def close(self) -> None:
        """Close the database connection."""
        if self._connection:
            await self._connection.close()
            self._connection = None
            logger.info("Database connection closed")
    
    async def seed(self) -> int:
        """
        Seed the database with initial mapping data.
        
        Returns:
            Number of rows inserted.
        """
        if not self._connection:
            raise RuntimeError("Database not connected")
        
        logger.info("Seeding database with initial mappings")
        
        inserted = 0
        for row in SEED_DATA:
            try:
                await self._connection.execute(
                    """
                    INSERT OR IGNORE INTO mappings 
                    (concept, source_system, source_code, target_system, target_code, target_display)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    row,
                )
                inserted += 1
            except Exception as e:
                logger.warning("Failed to insert seed row", row=row, error=str(e))
        
        await self._connection.commit()
        logger.info("Database seeded", rows_inserted=inserted)
        
        return inserted
    
    async def get_mapping(
        self,
        concept: str,
        source_system: str,
        source_code: str,
        target_system: str,
    ) -> Optional[Dict[str, Any]]:
        """
        Look up a mapping in the database.
        
        Args:
            concept: The concept type (e.g., 'gender').
            source_system: The source coding system.
            source_code: The code in the source system.
            target_system: The target coding system.
            
        Returns:
            The mapping result, or None if not found.
        """
        if not self._connection:
            raise RuntimeError("Database not connected")
        
        logger.debug(
            "Looking up local mapping",
            concept=concept,
            source_system=source_system,
            source_code=source_code,
            target_system=target_system,
        )
        
        try:
            cursor = await self._connection.execute(
                """
                SELECT target_code, target_display
                FROM mappings
                WHERE concept = ? 
                  AND source_system = ?
                  AND source_code = ?
                  AND target_system = ?
                """,
                (concept, source_system, source_code, target_system),
            )
            
            row = await cursor.fetchone()
            
            if row:
                metrics.db_queries_total.labels(status="found").inc()
                return {
                    "target_code": row["target_code"],
                    "target_display": row["target_display"],
                }
            
            metrics.db_queries_total.labels(status="not_found").inc()
            return None
            
        except Exception as e:
            logger.error("Database query failed", error=str(e))
            metrics.db_queries_total.labels(status="error").inc()
            return None
    
    async def count_mappings(self) -> int:
        """Get the total count of mappings in the database."""
        if not self._connection:
            return 0
        
        cursor = await self._connection.execute("SELECT COUNT(*) FROM mappings")
        row = await cursor.fetchone()
        return row[0] if row else 0


# Global database instance
_database: Optional[Database] = None


async def get_database() -> Database:
    """Get the database singleton, initializing if needed."""
    global _database
    if _database is None:
        _database = Database()
        await _database.connect()
        await _database.seed()
    return _database


async def close_database() -> None:
    """Close the database connection."""
    global _database
    if _database:
        await _database.close()
        _database = None
