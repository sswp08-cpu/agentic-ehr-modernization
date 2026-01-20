#!/usr/bin/env python3
"""
Generate Migration Report Script.

Connects to the audit database and outputs a daily summary (CSV)
of patients processed, success rate, and common errors.

Usage:
    python generate_migration_report.py [--date YYYY-MM-DD] [--output report.csv]
"""

import argparse
import asyncio
import csv
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import asyncpg


async def get_daily_summary(
    conn: asyncpg.Connection,
    date: datetime,
) -> list[dict]:
    """
    Get summary statistics for a specific date.
    
    Args:
        conn: Database connection.
        date: The date to report on.
        
    Returns:
        List of summary records.
    """
    start = datetime.combine(date, datetime.min.time())
    end = start + timedelta(days=1)
    
    rows = await conn.fetch(
        """
        SELECT 
            service,
            outcome,
            COUNT(*) as event_count,
            COUNT(DISTINCT patient_id) as unique_patients
        FROM audit_events
        WHERE timestamp >= $1 AND timestamp < $2
        GROUP BY service, outcome
        ORDER BY service, outcome
        """,
        start,
        end,
    )
    
    return [dict(row) for row in rows]


async def get_patient_details(
    conn: asyncpg.Connection,
    date: datetime,
) -> list[dict]:
    """
    Get per-patient details for a specific date.
    
    Args:
        conn: Database connection.
        date: The date to report on.
        
    Returns:
        List of patient records.
    """
    start = datetime.combine(date, datetime.min.time())
    end = start + timedelta(days=1)
    
    rows = await conn.fetch(
        """
        SELECT 
            patient_id,
            MIN(timestamp) as started_at,
            MAX(timestamp) as completed_at,
            ARRAY_AGG(DISTINCT action) as actions,
            BOOL_OR(outcome = 'failed') as has_failure,
            BOOL_OR(outcome = 'success' AND action = 'save_result') as completed
        FROM audit_events
        WHERE timestamp >= $1 AND timestamp < $2
          AND patient_id IS NOT NULL
        GROUP BY patient_id
        ORDER BY started_at
        """,
        start,
        end,
    )
    
    return [dict(row) for row in rows]


async def get_common_errors(
    conn: asyncpg.Connection,
    date: datetime,
    limit: int = 10,
) -> list[dict]:
    """
    Get the most common errors for a specific date.
    
    Args:
        conn: Database connection.
        date: The date to report on.
        limit: Maximum number of errors to return.
        
    Returns:
        List of error records.
    """
    start = datetime.combine(date, datetime.min.time())
    end = start + timedelta(days=1)
    
    rows = await conn.fetch(
        """
        SELECT 
            action,
            details->>'error' as error_message,
            COUNT(*) as count
        FROM audit_events
        WHERE timestamp >= $1 AND timestamp < $2
          AND outcome = 'failed'
          AND details IS NOT NULL
        GROUP BY action, details->>'error'
        ORDER BY count DESC
        LIMIT $3
        """,
        start,
        end,
        limit,
    )
    
    return [dict(row) for row in rows]


async def main():
    parser = argparse.ArgumentParser(description="Generate migration report")
    parser.add_argument(
        "--date",
        type=str,
        default=None,
        help="Date to report (YYYY-MM-DD), defaults to yesterday"
    )
    parser.add_argument(
        "--output",
        type=str,
        default=None,
        help="Output CSV file path"
    )
    args = parser.parse_args()
    
    # Parse date
    if args.date:
        report_date = datetime.strptime(args.date, "%Y-%m-%d")
    else:
        report_date = datetime.now() - timedelta(days=1)
    
    date_str = report_date.strftime("%Y-%m-%d")
    
    # Output path
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = Path(f"migration_report_{date_str}.csv")
    
    # Get configuration from environment
    db_url = os.environ.get(
        "AUDIT_DATABASE_URL",
        "postgresql://postgres:postgres@localhost:5433/fhir_audit"
    )
    
    print("=" * 60)
    print("  FHIR Migration Report Generator")
    print("=" * 60)
    print(f"Date: {date_str}")
    print(f"Output: {output_path}")
    print()
    
    # Connect to database
    try:
        conn = await asyncpg.connect(db_url)
    except Exception as e:
        print(f"ERROR: Could not connect to database: {e}")
        sys.exit(1)
    
    try:
        # Get data
        summary = await get_daily_summary(conn, report_date)
        patients = await get_patient_details(conn, report_date)
        errors = await get_common_errors(conn, report_date)
        
        # Calculate metrics
        total_patients = len(patients)
        completed = sum(1 for p in patients if p["completed"])
        failed = sum(1 for p in patients if p["has_failure"] and not p["completed"])
        success_rate = (completed / total_patients * 100) if total_patients > 0 else 0
        
        # Print summary
        print("Summary")
        print("-" * 40)
        print(f"Total patients processed: {total_patients}")
        print(f"Completed successfully:   {completed}")
        print(f"Failed:                   {failed}")
        print(f"Success rate:             {success_rate:.1f}%")
        print()
        
        if errors:
            print("Common Errors")
            print("-" * 40)
            for e in errors[:5]:
                print(f"  [{e['count']}x] {e['action']}: {e['error_message'] or 'Unknown'}")
            print()
        
        # Write CSV
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            
            # Header
            writer.writerow([
                "patient_id",
                "started_at",
                "completed_at",
                "status",
                "actions"
            ])
            
            # Data rows
            for p in patients:
                status = "completed" if p["completed"] else ("failed" if p["has_failure"] else "pending")
                writer.writerow([
                    p["patient_id"],
                    p["started_at"].isoformat() if p["started_at"] else "",
                    p["completed_at"].isoformat() if p["completed_at"] else "",
                    status,
                    ", ".join(p["actions"]) if p["actions"] else ""
                ])
        
        print(f"Report saved to: {output_path}")
        
    finally:
        await conn.close()
    
    print()
    print("Done!")


if __name__ == "__main__":
    asyncio.run(main())
