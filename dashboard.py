"""
FHIR Migration Pipeline - Streamlit Dashboard
==============================================

A real-time monitoring and demo dashboard for the agentic EHR migration system.

Prerequisites:
    1. Start all backend services:
       - Prometheus at localhost:9090
       - Loki at localhost:3100
       - Orchestrator at localhost:8002
       - Agent Service at localhost:8001
       
    2. Install dependencies:
       pip install -r requirements-dashboard.txt
       
    3. Run the dashboard:
       streamlit run dashboard.py

Author: FHIR Migration Team
Version: 1.0.0
"""

import json
import time
from datetime import datetime, timedelta
from typing import Optional

import requests
import streamlit as st
from faker import Faker

# =============================================================================
# Configuration
# =============================================================================

PROMETHEUS_URL = "http://localhost:9090"
LOKI_URL = "http://localhost:3100"
ORCHESTRATOR_URL = "http://localhost:8002"
AGENT_URL = "http://localhost:8001"

# Initialize Faker for synthetic data
fake = Faker()

# =============================================================================
# Page Configuration
# =============================================================================

st.set_page_config(
    page_title="FHIR Migration Dashboard",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS for better styling
st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 20px;
        border-radius: 10px;
        color: white;
    }
    .stMetric {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #0f3460;
    }
    .log-viewer {
        font-family: 'Courier New', monospace;
        font-size: 12px;
    }
    .pipeline-step {
        padding: 10px;
        margin: 5px;
        border-radius: 5px;
        text-align: center;
    }
    .step-pending { background-color: #3d3d3d; color: white; }
    .step-running { background-color: #ffc107; color: black; }
    .step-complete { background-color: #28a745; color: white; }
    .step-error { background-color: #dc3545; color: white; }
</style>
""", unsafe_allow_html=True)

# =============================================================================
# Helper Functions
# =============================================================================

def query_prometheus(query: str) -> Optional[float]:
    """Query Prometheus for a single metric value."""
    try:
        response = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query",
            params={"query": query},
            timeout=5,
        )
        data = response.json()
        if data.get("status") == "success" and data.get("data", {}).get("result"):
            return float(data["data"]["result"][0]["value"][1])
        return None
    except Exception as e:
        return None


def query_prometheus_range(query: str, minutes: int = 15) -> list:
    """Query Prometheus for metric values over a time range."""
    try:
        end = datetime.now()
        start = end - timedelta(minutes=minutes)
        
        response = requests.get(
            f"{PROMETHEUS_URL}/api/v1/query_range",
            params={
                "query": query,
                "start": start.timestamp(),
                "end": end.timestamp(),
                "step": "30s",
            },
            timeout=5,
        )
        data = response.json()
        if data.get("status") == "success" and data.get("data", {}).get("result"):
            values = data["data"]["result"][0]["values"]
            return [(datetime.fromtimestamp(ts), float(val)) for ts, val in values]
        return []
    except Exception:
        return []


def fetch_loki_logs(limit: int = 20) -> list:
    """Fetch recent logs from Loki."""
    try:
        end = datetime.now()
        start = end - timedelta(minutes=5)
        
        response = requests.get(
            f"{LOKI_URL}/loki/api/v1/query_range",
            params={
                "query": '{job=~".+"}',
                "start": int(start.timestamp() * 1e9),
                "end": int(end.timestamp() * 1e9),
                "limit": limit,
            },
            timeout=5,
        )
        data = response.json()
        logs = []
        
        if data.get("status") == "success":
            for stream in data.get("data", {}).get("result", []):
                service = stream.get("stream", {}).get("container", "unknown")
                for value in stream.get("values", []):
                    timestamp = datetime.fromtimestamp(int(value[0]) / 1e9)
                    message = value[1]
                    logs.append({
                        "timestamp": timestamp,
                        "service": service,
                        "message": message,
                    })
        
        # Sort by timestamp descending
        logs.sort(key=lambda x: x["timestamp"], reverse=True)
        return logs[:limit]
        
    except Exception as e:
        return [{"timestamp": datetime.now(), "service": "error", "message": f"Failed to fetch logs: {e}"}]


def generate_synthetic_patient() -> dict:
    """Generate a synthetic patient record using Faker."""
    return {
        "patient_id": f"P{fake.random_number(digits=5, fix_len=True)}",
        "first_name": fake.first_name(),
        "last_name": fake.last_name(),
        "gender_code": fake.random_element(["M", "F", "O"]),
        "birth_date": fake.date_of_birth(minimum_age=18, maximum_age=90).isoformat(),
        "medical_record_number": f"MRN-{fake.random_number(digits=8, fix_len=True)}",
        "address": fake.address().replace("\n", ", "),
        "phone": fake.phone_number(),
    }


def transform_to_fhir(legacy: dict) -> dict:
    """Transform legacy patient data to FHIR R4 format."""
    gender_map = {"M": "male", "F": "female", "O": "other"}
    
    return {
        "resourceType": "Patient",
        "id": legacy["patient_id"],
        "meta": {
            "versionId": "1",
            "lastUpdated": datetime.now().isoformat() + "Z"
        },
        "identifier": [
            {
                "system": "http://hospital.example.org/mrn",
                "value": legacy["medical_record_number"]
            }
        ],
        "name": [
            {
                "use": "official",
                "family": legacy["last_name"],
                "given": [legacy["first_name"]]
            }
        ],
        "gender": gender_map.get(legacy["gender_code"], "unknown"),
        "birthDate": legacy["birth_date"],
        "telecom": [
            {
                "system": "phone",
                "value": legacy["phone"]
            }
        ],
        "address": [
            {
                "text": legacy["address"]
            }
        ]
    }


def trigger_migration(patient_id: str) -> dict:
    """Trigger a migration via the orchestrator API."""
    try:
        response = requests.post(
            f"{ORCHESTRATOR_URL}/trigger",
            json={"patient_ids": [patient_id]},
            headers={"Authorization": "Bearer dev-key-123"},
            timeout=10,
        )
        return {"success": True, "data": response.json()}
    except Exception as e:
        return {"success": False, "error": str(e)}


def create_pipeline_graph(current_step: int = 0, error: bool = False) -> str:
    """Create a Graphviz DOT representation of the pipeline."""
    steps = ["Extract", "Map", "Validate", "Save"]
    colors = []
    
    for i, step in enumerate(steps):
        if error and i == current_step:
            colors.append("#dc3545")  # Red for error
        elif i < current_step:
            colors.append("#28a745")  # Green for complete
        elif i == current_step:
            colors.append("#ffc107")  # Yellow for running
        else:
            colors.append("#6c757d")  # Gray for pending
    
    dot = """
    digraph pipeline {
        rankdir=LR;
        node [shape=box, style="filled,rounded", fontname="Arial", fontsize=12];
        edge [color="#888888"];
        
        Extract [fillcolor="%s", fontcolor="white"];
        Map [fillcolor="%s", fontcolor="white"];
        Validate [fillcolor="%s", fontcolor="white"];
        Save [fillcolor="%s", fontcolor="white"];
        
        Extract -> Map -> Validate -> Save;
    }
    """ % tuple(colors)
    
    return dot


# =============================================================================
# Main Dashboard
# =============================================================================

def main():
    # Header
    st.title("🏥 FHIR Migration Pipeline Dashboard")
    st.markdown("Real-time monitoring for the agentic EHR migration system")
    
    # Sidebar
    with st.sidebar:
        st.header("🎮 Demo Controller")
        
        # Demo migration button
        if st.button("▶️ Run a Demo Migration", use_container_width=True, type="primary"):
            st.session_state.demo_running = True
            st.session_state.demo_patient = generate_synthetic_patient()
            st.session_state.demo_step = 0
            st.session_state.demo_error = False
            st.rerun()
        
        st.divider()
        
        # Live Log Viewer
        st.header("📜 Live Logs")
        
        # Auto-refresh toggle
        auto_refresh = st.checkbox("Auto-refresh logs", value=True)
        
        if auto_refresh:
            # Fetch logs
            logs = fetch_loki_logs(20)
            
            # Format and display logs
            log_text = ""
            for log in logs:
                ts = log["timestamp"].strftime("%H:%M:%S")
                svc = log["service"][:15].ljust(15)
                msg = log["message"][:80]
                
                # Try to parse JSON logs
                try:
                    parsed = json.loads(msg)
                    msg = parsed.get("event", parsed.get("message", msg))[:80]
                except:
                    pass
                
                log_text += f"{ts} | {svc} | {msg}\n"
            
            st.code(log_text if log_text else "No logs available", language="text")
            
            # Auto-refresh every 3 seconds
            time.sleep(0.1)  # Small delay to prevent UI flicker
        
        st.divider()
        
        # Service Status
        st.header("🔌 Service Status")
        
        services = [
            ("Prometheus", PROMETHEUS_URL),
            ("Loki", LOKI_URL),
            ("Orchestrator", f"{ORCHESTRATOR_URL}/health"),
            ("Agent", f"{AGENT_URL}/health"),
        ]
        
        for name, url in services:
            try:
                if "health" in url:
                    resp = requests.get(url, timeout=2)
                else:
                    resp = requests.get(f"{url}/-/healthy", timeout=2)
                status = "🟢" if resp.status_code == 200 else "🟡"
            except:
                status = "🔴"
            st.text(f"{status} {name}")
    
    # Main Content
    col1, col2, col3 = st.columns(3)
    
    # Metrics Cards
    with col1:
        patients = query_prometheus("sum(migration_patients_processed_total)") or 0
        st.metric(
            label="📊 Patients Processed",
            value=int(patients),
            delta=None,
        )
    
    with col2:
        requests_total = query_prometheus("sum(map_requests_total)") or 0
        st.metric(
            label="🔄 Agent Mappings",
            value=int(requests_total),
            delta=None,
        )
    
    with col3:
        errors = query_prometheus("sum(map_errors_total)") or 0
        st.metric(
            label="⚠️ Errors",
            value=int(errors),
            delta=None,
        )
    
    st.divider()
    
    # Charts
    st.subheader("📈 Migration Activity (Last 15 Minutes)")
    
    chart_data = query_prometheus_range("sum(migration_patients_processed_total)", 15)
    
    if chart_data:
        import pandas as pd
        df = pd.DataFrame(chart_data, columns=["Time", "Patients Processed"])
        df = df.set_index("Time")
        st.line_chart(df)
    else:
        st.info("📊 No metrics data available. Make sure Prometheus is running and has data.")
    
    st.divider()
    
    # Demo Migration Flow
    if st.session_state.get("demo_running"):
        st.subheader("🚀 Demo Migration in Progress")
        
        patient = st.session_state.demo_patient
        step = st.session_state.get("demo_step", 0)
        
        # Pipeline visualization
        st.graphviz_chart(create_pipeline_graph(step, st.session_state.get("demo_error", False)))
        
        # Animate through steps
        steps = ["Extracting from legacy system...", "Mapping to FHIR format...", "Validating FHIR resource...", "Saving result..."]
        
        if step < len(steps):
            st.info(f"⏳ Step {step + 1}/4: {steps[step]}")
            
            # Simulate step progression
            progress = st.progress(0)
            for i in range(100):
                time.sleep(0.02)
                progress.progress(i + 1)
            
            st.session_state.demo_step = step + 1
            st.rerun()
        else:
            st.success("✅ Migration completed successfully!")
            
            # Data Comparison
            st.subheader("📋 Data Comparison")
            
            col_left, col_right = st.columns(2)
            
            with col_left:
                with st.expander("📤 Legacy Patient Data (Source)", expanded=True):
                    st.json(patient)
            
            with col_right:
                fhir_patient = transform_to_fhir(patient)
                with st.expander("📥 FHIR Patient Resource (Target)", expanded=True):
                    st.json(fhir_patient)
            
            # Reset button
            if st.button("🔄 Reset Demo"):
                st.session_state.demo_running = False
                st.session_state.demo_patient = None
                st.session_state.demo_step = 0
                st.rerun()
    else:
        st.info("👈 Click **'Run a Demo Migration'** in the sidebar to see the pipeline in action!")
    
    # Footer
    st.divider()
    st.caption("FHIR Migration Pipeline Dashboard v1.0.0 | Refresh rate: 3 seconds")


# =============================================================================
# Entry Point
# =============================================================================

if __name__ == "__main__":
    # Initialize session state
    if "demo_running" not in st.session_state:
        st.session_state.demo_running = False
    if "demo_patient" not in st.session_state:
        st.session_state.demo_patient = None
    if "demo_step" not in st.session_state:
        st.session_state.demo_step = 0
    
    main()
