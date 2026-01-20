"""
Async PostgreSQL database manager using asyncpg.

Provides secure, pooled connections to the EHR database with
parameterized queries to prevent SQL injection.
"""

import re
from typing import Any

import asyncpg
from asyncpg import Pool, Connection

from config import Settings
from logging_config import get_logger, LogContext


logger = get_logger("database")


class DatabaseError(Exception):
    """Base exception for database operations."""
    pass


class ConnectionError(DatabaseError):
    """Database connection failed."""
    pass


class QueryError(DatabaseError):
    """Database query failed."""
    pass


class ValidationError(DatabaseError):
    """Input validation failed."""
    pass


class DatabaseManager:
    """
    Manages async PostgreSQL connections with connection pooling.
    
    Security measures:
    - All queries use parameterized statements (no string interpolation)
    - Input validation before query execution
    - Connection timeouts for resilience
    """
    
    # Validation patterns
    PATIENT_ID_PATTERN = re.compile(r"^[A-Za-z0-9\-_]{1,50}$")
    NAME_MAX_LENGTH = 100
    SEARCH_LIMIT_MIN = 1
    SEARCH_LIMIT_MAX = 100
    
    def __init__(self, settings: Settings) -> None:
        """
        Initialize the database manager.
        
        Args:
            settings: Application settings containing database configuration.
        """
        self.settings = settings
        self._pool: Pool | None = None
    
    async def connect(self) -> None:
        """
        Establish the database connection pool.
        
        Raises:
            ConnectionError: If connection to the database fails.
        """
        try:
            logger.info(
                "Connecting to database",
                pool_min_size=self.settings.database_pool_min_size,
                pool_max_size=self.settings.database_pool_max_size,
            )
            
            self._pool = await asyncpg.create_pool(
                self.settings.database_url,
                min_size=self.settings.database_pool_min_size,
                max_size=self.settings.database_pool_max_size,
                command_timeout=self.settings.database_command_timeout,
            )
            
            # Test the connection
            async with self._pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
            
            logger.info("Database connection established successfully")
            
        except Exception as e:
            logger.error(
                "Failed to connect to database",
                error=str(e),
                error_type=type(e).__name__,
            )
            raise ConnectionError(f"Failed to connect to database: {e}") from e
    
    async def disconnect(self) -> None:
        """Close the database connection pool."""
        if self._pool:
            logger.info("Closing database connection pool")
            await self._pool.close()
            self._pool = None
            logger.info("Database connection pool closed")
    
    def _validate_patient_id(self, patient_id: str) -> str:
        """
        Validate and sanitize patient ID.
        
        Args:
            patient_id: The patient ID to validate.
            
        Returns:
            The validated patient ID.
            
        Raises:
            ValidationError: If the patient ID is invalid.
        """
        if not patient_id:
            raise ValidationError("Patient ID cannot be empty")
        
        patient_id = patient_id.strip()
        
        if not self.PATIENT_ID_PATTERN.match(patient_id):
            raise ValidationError(
                "Invalid patient ID format. Must be alphanumeric with optional "
                "hyphens or underscores, max 50 characters."
            )
        
        return patient_id
    
    def _validate_name_fragment(self, name_fragment: str) -> str:
        """
        Validate and sanitize name search fragment.
        
        Args:
            name_fragment: The name fragment to search for.
            
        Returns:
            The validated and sanitized name fragment.
            
        Raises:
            ValidationError: If the name fragment is invalid.
        """
        if not name_fragment:
            raise ValidationError("Name fragment cannot be empty")
        
        # Strip and limit length
        name_fragment = name_fragment.strip()[:self.NAME_MAX_LENGTH]
        
        if len(name_fragment) < 1:
            raise ValidationError("Name fragment must have at least 1 character")
        
        # Remove any SQL-like patterns (extra safety, though we use parameterized queries)
        # This is defense in depth - the parameterized query is the primary protection
        if any(char in name_fragment for char in [";", "--", "/*", "*/"]):
            raise ValidationError("Invalid characters in name fragment")
        
        return name_fragment
    
    def _validate_limit(self, limit: int) -> int:
        """
        Validate search limit parameter.
        
        Args:
            limit: The requested limit.
            
        Returns:
            The validated limit, clamped to valid range.
        """
        return max(self.SEARCH_LIMIT_MIN, min(limit, self.SEARCH_LIMIT_MAX))
    
    async def get_patient_by_id(self, patient_id: str) -> dict[str, Any] | None:
        """
        Retrieve a patient by their unique ID.
        
        Args:
            patient_id: The patient's unique identifier.
            
        Returns:
            Patient data as a dictionary, or None if not found.
            
        Raises:
            ValidationError: If the patient ID is invalid.
            QueryError: If the database query fails.
        """
        with LogContext(tool="get_patient_by_id", patient_id=patient_id):
            # Validate input
            validated_id = self._validate_patient_id(patient_id)
            
            logger.info("Fetching patient by ID", validated_patient_id=validated_id)
            
            if not self._pool:
                raise ConnectionError("Database connection not established")
            
            try:
                async with self._pool.acquire() as conn:
                    # SECURITY: Using parameterized query - $1 is a placeholder
                    row = await conn.fetchrow(
                        """
                        SELECT 
                            patient_id,
                            first_name,
                            last_name,
                            date_of_birth,
                            gender,
                            medical_record_number,
                            created_at,
                            updated_at
                        FROM patients
                        WHERE patient_id = $1
                        """,
                        validated_id,
                    )
                    
                    if row:
                        result = dict(row)
                        # Convert datetime objects to ISO format strings for JSON serialization
                        for key in ["date_of_birth", "created_at", "updated_at"]:
                            if result.get(key):
                                result[key] = result[key].isoformat()
                        
                        logger.info("Patient found", patient_id=validated_id)
                        return result
                    else:
                        logger.info("Patient not found", patient_id=validated_id)
                        return None
                        
            except asyncpg.PostgresError as e:
                logger.error(
                    "Database query failed",
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise QueryError(f"Failed to retrieve patient: {e}") from e
    
    async def search_patients(
        self,
        name_fragment: str,
        limit: int = 10,
    ) -> list[dict[str, Any]]:
        """
        Search for patients by name fragment (case-insensitive).
        
        Args:
            name_fragment: Partial name to search for.
            limit: Maximum number of results to return (1-100).
            
        Returns:
            List of matching patient records.
            
        Raises:
            ValidationError: If the search parameters are invalid.
            QueryError: If the database query fails.
        """
        with LogContext(tool="search_patients", name_fragment=name_fragment, limit=limit):
            # Validate inputs
            validated_fragment = self._validate_name_fragment(name_fragment)
            validated_limit = self._validate_limit(limit)
            
            logger.info(
                "Searching patients",
                validated_fragment=validated_fragment,
                validated_limit=validated_limit,
            )
            
            if not self._pool:
                raise ConnectionError("Database connection not established")
            
            try:
                async with self._pool.acquire() as conn:
                    # SECURITY: Using parameterized query with ILIKE for case-insensitive search
                    # The % wildcards are added in the parameter, not string concatenation
                    search_pattern = f"%{validated_fragment}%"
                    
                    rows = await conn.fetch(
                        """
                        SELECT 
                            patient_id,
                            first_name,
                            last_name,
                            date_of_birth,
                            gender,
                            medical_record_number,
                            created_at,
                            updated_at
                        FROM patients
                        WHERE 
                            first_name ILIKE $1 
                            OR last_name ILIKE $1
                        ORDER BY last_name, first_name
                        LIMIT $2
                        """,
                        search_pattern,
                        validated_limit,
                    )
                    
                    results = []
                    for row in rows:
                        record = dict(row)
                        # Convert datetime objects to ISO format strings
                        for key in ["date_of_birth", "created_at", "updated_at"]:
                            if record.get(key):
                                record[key] = record[key].isoformat()
                        results.append(record)
                    
                    logger.info(
                        "Search completed",
                        results_count=len(results),
                    )
                    return results
                    
            except asyncpg.PostgresError as e:
                logger.error(
                    "Database query failed",
                    error=str(e),
                    error_type=type(e).__name__,
                )
                raise QueryError(f"Failed to search patients: {e}") from e


# Global database manager instance
_db_manager: DatabaseManager | None = None


async def get_database() -> DatabaseManager:
    """
    Get the database manager singleton.
    
    Returns:
        The initialized database manager.
        
    Raises:
        RuntimeError: If the database has not been initialized.
    """
    if _db_manager is None:
        raise RuntimeError("Database has not been initialized. Call init_database() first.")
    return _db_manager


async def init_database(settings: Settings) -> DatabaseManager:
    """
    Initialize the database manager singleton.
    
    Args:
        settings: Application settings.
        
    Returns:
        The initialized database manager.
    """
    global _db_manager
    _db_manager = DatabaseManager(settings)
    await _db_manager.connect()
    return _db_manager


async def close_database() -> None:
    """Close the database connection pool."""
    global _db_manager
    if _db_manager:
        await _db_manager.disconnect()
        _db_manager = None
