#!/usr/bin/env python3
"""
Emergency Pause Script.

Sets a Redis flag to pause all workflow processing. The orchestrator's
entry node checks this flag and blocks new workflows when set.

Usage:
    python emergency_pause.py pause    # Enable pause
    python emergency_pause.py resume   # Disable pause
    python emergency_pause.py status   # Check current status
"""

import argparse
import os
import sys

import redis


PAUSE_KEY = "fhir_migration:emergency_pause"
PAUSE_REASON_KEY = "fhir_migration:pause_reason"


def get_redis_client() -> redis.Redis:
    """Get a Redis client from environment configuration."""
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")
    return redis.from_url(redis_url)


def enable_pause(client: redis.Redis, reason: str = None) -> None:
    """Enable the emergency pause flag."""
    client.set(PAUSE_KEY, "1")
    if reason:
        client.set(PAUSE_REASON_KEY, reason)
    else:
        client.delete(PAUSE_REASON_KEY)
    
    print("=" * 60)
    print("  EMERGENCY PAUSE ENABLED")
    print("=" * 60)
    print()
    print("All new workflow processing is now BLOCKED.")
    print("Existing in-flight workflows will complete.")
    print()
    if reason:
        print(f"Reason: {reason}")
        print()
    print("To resume processing, run:")
    print("  python emergency_pause.py resume")
    print()


def disable_pause(client: redis.Redis) -> None:
    """Disable the emergency pause flag."""
    client.delete(PAUSE_KEY)
    client.delete(PAUSE_REASON_KEY)
    
    print("=" * 60)
    print("  EMERGENCY PAUSE DISABLED")
    print("=" * 60)
    print()
    print("Workflow processing has been RESUMED.")
    print("New workflows will now be accepted.")
    print()


def check_status(client: redis.Redis) -> bool:
    """Check and display the current pause status."""
    is_paused = client.get(PAUSE_KEY) == b"1"
    reason = client.get(PAUSE_REASON_KEY)
    
    print("=" * 60)
    print("  Emergency Pause Status")
    print("=" * 60)
    print()
    
    if is_paused:
        print("Status: PAUSED")
        if reason:
            print(f"Reason: {reason.decode()}")
    else:
        print("Status: RUNNING (normal)")
    
    print()
    return is_paused


def main():
    parser = argparse.ArgumentParser(
        description="Emergency pause control for FHIR migration"
    )
    parser.add_argument(
        "action",
        choices=["pause", "resume", "status"],
        help="Action to perform"
    )
    parser.add_argument(
        "--reason",
        type=str,
        default=None,
        help="Reason for the pause (optional)"
    )
    args = parser.parse_args()
    
    # Connect to Redis
    try:
        client = get_redis_client()
        client.ping()
    except Exception as e:
        print(f"ERROR: Could not connect to Redis: {e}")
        print()
        print("Make sure Redis is running and REDIS_URL is set correctly.")
        sys.exit(1)
    
    # Perform action
    if args.action == "pause":
        enable_pause(client, args.reason)
    elif args.action == "resume":
        disable_pause(client)
    elif args.action == "status":
        is_paused = check_status(client)
        sys.exit(1 if is_paused else 0)


if __name__ == "__main__":
    main()
