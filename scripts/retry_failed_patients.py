#!/usr/bin/env python3
"""
Retry Failed Patients Script.

Queries the audit_events table for failed outcomes and re-submits
those patient IDs to the orchestrator for reprocessing.

Usage:
    python retry_failed_patients.py [--dry-run] [--limit N]
"""

import argparse
import asyncio
import os
import sys
from datetime import datetime, timedelta

import asyncpg
import httpx


async def get_failed_patients(
    conn: asyncpg.Connection,
    since_hours: int = 24,
    limit: int = 100,
) -> list[dict]:
    """
    Get patients with failed outcomes from the audit database.
    
    Args:
        conn: Database connection.
        since_hours: Only consider failures in the last N hours.
        limit: Maximum number of patients to return.
        
    Returns:
        List of patient records with failure details.
    """
    since = datetime.utcnow() - timedelta(hours=since_hours)
    
    rows = await conn.fetch(
        """
        SELECT DISTINCT ON (patient_id)
            patient_id,
            action,
            details,
            timestamp as last_failure
        FROM audit_events
        WHERE outcome = 'failed'
          AND patient_id IS NOT NULL
          AND timestamp > $1
        ORDER BY patient_id, timestamp DESC
        LIMIT $2
        """,
        since,
        limit,
    )
    
    return [dict(row) for row in rows]


async def check_already_succeeded(
    conn: asyncpg.Connection,
    patient_id: str,
) -> bool:
    """Check if a patient has succeeded after their last failure."""
    row = await conn.fetchrow(
        """
        SELECT 1 FROM audit_events
        WHERE patient_id = $1
          AND outcome = 'success'
          AND action = 'save_result'
          AND timestamp > (
              SELECT MAX(timestamp) FROM audit_events
              WHERE patient_id = $1 AND outcome = 'failed'
          )
        """,
        patient_id,
    )
    return row is not None


async def trigger_reprocessing(
    orchestrator_url: str,
    patient_ids: list[str],
    api_key: str,
) -> dict:
    """
    Trigger reprocessing of failed patients.
    
    Args:
        orchestrator_url: URL of the orchestrator service.
        patient_ids: List of patient IDs to reprocess.
        api_key: API key for authentication.
        
    Returns:
        Response from the orchestrator.
    """
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            f"{orchestrator_url}/trigger",
            json={"patient_ids": patient_ids},
            headers={"Authorization": f"Bearer {api_key}"},
        )
        response.raise_for_status()
        return response.json()


async def main():
    parser = argparse.ArgumentParser(description="Retry failed patients")
    parser.add_argument("--dry-run", action="store_true", help="Don't actually retry")
    parser.add_argument("--limit", type=int, default=100, help="Max patients to retry")
    parser.add_argument("--hours", type=int, default=24, help="Look back N hours")
    args = parser.parse_args()
    
    # Get configuration from environment
    db_url = os.environ.get(
        "AUDIT_DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5433/fhir_audit"
    )
    orchestrator_url = os.environ.get(
        "ORCHESTRATOR_URL",
        "http://localhost:8002"
    )
    api_key = os.environ.get("ORCHESTRATOR_API_KEY", "dev-key-123")
    
    print("=" * 60)
    print("  Retry Failed Patients")
    print("=" * 60)
    print(f"Database: {db_url.split('@')[1] if '@' in db_url else db_url}")
    print(f"Orchestrator: {orchestrator_url}")
    print(f"Dry run: {args.dry_run}")
    print(f"Looking back: {args.hours} hours")
    print()
    
    # Connect to database
    try:
        conn = await asyncpg.connect(db_url)
    except Exception as e:
        print(f"ERROR: Could not connect to database: {e}")
        sys.exit(1)
    
    try:
        # Get failed patients
        failed = await get_failed_patients(conn, args.hours, args.limit)
        print(f"Found {len(failed)} patients with failures")
        
        if not failed:
            print("No patients to retry.")
            return
        
        # Filter out those that have succeeded since
        to_retry = []
        for patient in failed:
            if not await check_already_succeeded(conn, patient["patient_id"]):
                to_retry.append(patient)
            else:
                print(f"  SKIP {patient['patient_id']}: Already succeeded after failure")
        
        print(f"Patients to retry: {len(to_retry)}")
        print()
        
        if not to_retry:
            print("No patients need retrying.")
            return
        
        # Show what will be retried
        for p in to_retry[:10]:
            print(f"  - {p['patient_id']}: {p['action']} (failed at {p['last_failure']})")
        
        if len(to_retry) > 10:
            print(f"  ... and {len(to_retry) - 10} more")
        
        print()
        
        if args.dry_run:
            print("DRY RUN - would retry these patients")
            return
        
        # Trigger reprocessing
        patient_ids = [p["patient_id"] for p in to_retry]
        
        print(f"Triggering reprocessing for {len(patient_ids)} patients...")
        
        try:
            result = await trigger_reprocessing(orchestrator_url, patient_ids, api_key)
            print(f"Orchestrator response: {result}")
        except Exception as e:
            print(f"ERROR: Could not trigger reprocessing: {e}")
            print("You may need to manually trigger reprocessing.")
            
    finally:
        await conn.close()
    
    print()
    print("Done!")


if __name__ == "__main__":
    asyncio.run(main())
