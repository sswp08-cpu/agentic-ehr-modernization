#!/usr/bin/env python3
"""
=============================================================================
FHIR Migration Pipeline - Demo Cleanup
=============================================================================

Stops all demo containers and cleans up resources.

Usage:
    python cleanup_demo.py

Author: FHIR Migration Team
"""

import subprocess
import sys

# =============================================================================
# Console Colors
# =============================================================================

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    BOLD = '\033[1m'
    END = '\033[0m'

def print_status(message: str, status: str = "info"):
    """Print a colored status message."""
    icons = {
        "success": f"{Colors.GREEN}✓{Colors.END}",
        "error": f"{Colors.RED}✗{Colors.END}",
        "warning": f"{Colors.YELLOW}⚠{Colors.END}",
        "info": f"{Colors.BLUE}ℹ{Colors.END}",
    }
    print(f"  {icons.get(status, '•')} {message}")

# =============================================================================
# Cleanup Functions
# =============================================================================

def stop_docker_services():
    """Stop demo Docker services."""
    print_status("Stopping Docker demo services...", "info")
    
    try:
        result = subprocess.run(
            ["docker-compose", "-f", "docker-compose.demo.yml", "down", "-v"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        
        if result.returncode == 0:
            print_status("Docker services stopped", "success")
            return True
        else:
            print_status("No Docker services to stop", "warning")
            return False
            
    except FileNotFoundError:
        print_status("Docker not found", "warning")
        return False
    except Exception as e:
        print_status(f"Error: {e}", "error")
        return False

def remove_demo_containers():
    """Remove any remaining demo containers."""
    print_status("Removing demo containers...", "info")
    
    containers = [
        "fhir-demo-dashboard",
        "fhir-demo-prometheus",
        "fhir-demo-loki",
        "fhir-demo-agent",
    ]
    
    removed = 0
    for container in containers:
        try:
            result = subprocess.run(
                ["docker", "rm", "-f", container],
                capture_output=True,
                timeout=10,
            )
            if result.returncode == 0:
                removed += 1
        except Exception:
            pass
    
    if removed > 0:
        print_status(f"Removed {removed} container(s)", "success")
    else:
        print_status("No containers to remove", "info")

def remove_demo_network():
    """Remove the demo network."""
    print_status("Removing demo network...", "info")
    
    try:
        result = subprocess.run(
            ["docker", "network", "rm", "fhir-demo-network"],
            capture_output=True,
            timeout=10,
        )
        if result.returncode == 0:
            print_status("Network removed", "success")
        else:
            print_status("No network to remove", "info")
    except Exception:
        print_status("Could not remove network", "warning")

def kill_streamlit_processes():
    """Kill any running Streamlit processes."""
    print_status("Stopping Streamlit processes...", "info")
    
    try:
        if sys.platform == "win32":
            subprocess.run(
                ["taskkill", "/f", "/im", "streamlit.exe"],
                capture_output=True,
            )
        else:
            subprocess.run(
                ["pkill", "-f", "streamlit"],
                capture_output=True,
            )
        print_status("Streamlit processes stopped", "success")
    except Exception:
        print_status("No Streamlit processes to stop", "info")

# =============================================================================
# Main
# =============================================================================

def main():
    print()
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}")
    print(f"{Colors.BOLD}  🧹 FHIR Migration Pipeline - Demo Cleanup{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}")
    print()
    
    # Stop services
    stop_docker_services()
    remove_demo_containers()
    remove_demo_network()
    kill_streamlit_processes()
    
    print()
    print(f"{Colors.GREEN}{'=' * 60}{Colors.END}")
    print(f"{Colors.GREEN}  ✅ Cleanup complete!{Colors.END}")
    print(f"{Colors.GREEN}{'=' * 60}{Colors.END}")
    print()

if __name__ == "__main__":
    main()
