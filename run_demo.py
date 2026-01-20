#!/usr/bin/env python3
"""
=============================================================================
FHIR Migration Pipeline - Demo Launcher
=============================================================================

A user-friendly script to start all demo services with one command.

Usage:
    python run_demo.py

Requirements:
    - Python 3.9+
    - Docker Desktop (optional, for full stack)
    - OR just Python packages for standalone mode

Author: FHIR Migration Team
"""

import os
import sys
import time
import webbrowser
import subprocess
import shutil
from pathlib import Path

# =============================================================================
# Console Colors (Cross-platform)
# =============================================================================

class Colors:
    """ANSI color codes for console output."""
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
        "wait": f"{Colors.YELLOW}⏳{Colors.END}",
    }
    print(f"  {icons.get(status, '•')} {message}")

def print_header():
    """Print the demo header."""
    print()
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}")
    print(f"{Colors.BOLD}  🏥 FHIR Migration Pipeline - Demo Launcher{Colors.END}")
    print(f"{Colors.BOLD}{'=' * 60}{Colors.END}")
    print()

# =============================================================================
# System Checks
# =============================================================================

def check_python_version() -> bool:
    """Check if Python version is 3.9+."""
    version = sys.version_info
    if version >= (3, 9):
        print_status(f"Python {version.major}.{version.minor}.{version.micro}", "success")
        return True
    else:
        print_status(f"Python 3.9+ required (found {version.major}.{version.minor})", "error")
        return False

def check_docker() -> bool:
    """Check if Docker is installed and running."""
    docker_path = shutil.which("docker")
    if not docker_path:
        print_status("Docker not found (optional - using standalone mode)", "warning")
        return False
    
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=10,
        )
        if result.returncode == 0:
            print_status("Docker is running", "success")
            return True
        else:
            print_status("Docker installed but not running", "warning")
            return False
    except Exception:
        print_status("Docker check failed", "warning")
        return False

def check_streamlit() -> bool:
    """Check if Streamlit is installed."""
    try:
        import streamlit
        print_status(f"Streamlit {streamlit.__version__}", "success")
        return True
    except ImportError:
        print_status("Streamlit not installed", "error")
        print("    Run: pip install streamlit faker pandas graphviz")
        return False

# =============================================================================
# Service Management
# =============================================================================

def start_docker_demo() -> bool:
    """Start services using Docker Compose."""
    compose_file = Path("docker-compose.demo.yml")
    
    if not compose_file.exists():
        print_status("docker-compose.demo.yml not found", "error")
        return False
    
    print_status("Starting Docker services...", "wait")
    
    try:
        result = subprocess.run(
            ["docker-compose", "-f", "docker-compose.demo.yml", "up", "-d"],
            capture_output=True,
            text=True,
            timeout=120,
        )
        
        if result.returncode == 0:
            print_status("Docker services started", "success")
            return True
        else:
            print_status(f"Docker failed: {result.stderr[:100]}", "error")
            return False
            
    except subprocess.TimeoutExpired:
        print_status("Docker startup timeout", "error")
        return False
    except Exception as e:
        print_status(f"Docker error: {e}", "error")
        return False

def start_standalone_demo() -> subprocess.Popen:
    """Start the standalone Streamlit dashboard."""
    dashboard = Path("dashboard_standalone.py")
    
    if not dashboard.exists():
        print_status("dashboard_standalone.py not found", "error")
        return None
    
    print_status("Starting Streamlit dashboard...", "wait")
    
    try:
        # Start Streamlit in background
        process = subprocess.Popen(
            [sys.executable, "-m", "streamlit", "run", "dashboard_standalone.py",
             "--server.headless", "true"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        
        # Wait a moment for startup
        time.sleep(3)
        
        if process.poll() is None:
            print_status("Streamlit dashboard running", "success")
            return process
        else:
            print_status("Streamlit failed to start", "error")
            return None
            
    except Exception as e:
        print_status(f"Failed to start Streamlit: {e}", "error")
        return None

def wait_for_service(url: str, name: str, timeout: int = 30) -> bool:
    """Wait for a service to become healthy."""
    import urllib.request
    
    print_status(f"Waiting for {name}...", "wait")
    
    start = time.time()
    while time.time() - start < timeout:
        try:
            response = urllib.request.urlopen(url, timeout=2)
            if response.status == 200:
                print_status(f"{name} is ready", "success")
                return True
        except Exception:
            pass
        time.sleep(1)
    
    print_status(f"{name} timeout after {timeout}s", "warning")
    return False

def open_browser(url: str):
    """Open URL in the default browser."""
    print_status(f"Opening {url}", "info")
    try:
        webbrowser.open(url)
    except Exception as e:
        print_status(f"Could not open browser: {e}", "warning")
        print(f"    Please open manually: {url}")

# =============================================================================
# Main
# =============================================================================

def main():
    print_header()
    
    # System checks
    print(f"{Colors.BOLD}Checking requirements...{Colors.END}")
    
    if not check_python_version():
        sys.exit(1)
    
    docker_available = check_docker()
    streamlit_available = check_streamlit()
    
    if not streamlit_available and not docker_available:
        print()
        print_status("Neither Docker nor Streamlit available", "error")
        print("    Install Streamlit: pip install -r requirements-dashboard.txt")
        sys.exit(1)
    
    print()
    
    # Start services
    print(f"{Colors.BOLD}Starting demo services...{Colors.END}")
    
    process = None
    dashboard_url = "http://localhost:8501"
    
    if docker_available:
        # Use Docker for full stack
        if start_docker_demo():
            wait_for_service("http://localhost:8501", "Dashboard")
    else:
        # Fallback to standalone
        print_status("Using standalone mode (no monitoring stack)", "info")
        process = start_standalone_demo()
        
        if process:
            wait_for_service(dashboard_url, "Dashboard", timeout=10)
    
    print()
    
    # Open browser
    print(f"{Colors.BOLD}Launching dashboard...{Colors.END}")
    open_browser(dashboard_url)
    
    print()
    print(f"{Colors.GREEN}{'=' * 60}{Colors.END}")
    print(f"{Colors.GREEN}  🎉 Demo is running!{Colors.END}")
    print(f"{Colors.GREEN}{'=' * 60}{Colors.END}")
    print()
    print(f"  Dashboard: {Colors.BLUE}{dashboard_url}{Colors.END}")
    print()
    print("  Press Ctrl+C to stop the demo")
    print()
    
    # Keep running
    try:
        if process:
            process.wait()
        else:
            while True:
                time.sleep(1)
    except KeyboardInterrupt:
        print()
        print_status("Stopping demo...", "info")
        if process:
            process.terminate()
        print_status("Demo stopped", "success")

if __name__ == "__main__":
    main()
