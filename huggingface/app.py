"""
=============================================================================
FHIR Migration Dashboard - Hugging Face Spaces Entry Point
=============================================================================

This is the entry point for Hugging Face Spaces deployment.
It launches the Streamlit dashboard with mock data for demo purposes.

Deployment:
    1. Create a new Space on huggingface.co/spaces
    2. Select "Streamlit" as the SDK
    3. Upload this file as app.py
    4. Upload requirements.txt
    5. The Space will auto-build and deploy

Environment Variables (optional):
    - USE_MOCK_DATA: Set to "false" to try connecting to real services
    - PROMETHEUS_URL: Custom Prometheus URL
    - LOKI_URL: Custom Loki URL
"""

import os
import json
import time
import random
from datetime import datetime, timedelta
from typing import Optional

import streamlit as st
from faker import Faker

# =============================================================================
# Configuration
# =============================================================================

# Mock data flag - set to True for cloud deployment
USE_MOCK_DATA = os.environ.get("USE_MOCK_DATA", "true").lower() == "true"

# Service URLs (only used if USE_MOCK_DATA is False)
PROMETHEUS_URL = os.environ.get("PROMETHEUS_URL", "http://localhost:9090")
LOKI_URL = os.environ.get("LOKI_URL", "http://localhost:3100")

# Initialize Faker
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

# Custom CSS
st.markdown("""
<style>
    .stMetric {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 100%);
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #0f3460;
    }
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)

# =============================================================================
# Mock Data Functions (Used when real services aren't available)
# =============================================================================

def get_mock_metrics():
    """Generate mock metrics that simulate real system behavior."""
    if "base_patients" not in st.session_state:
        st.session_state.base_patients = random.randint(100, 500)
        st.session_state.base_mappings = random.randint(500, 2000)
        st.session_state.base_errors = random.randint(5, 20)
    
    return {
        "patients": st.session_state.base_patients + st.session_state.get("demo_count", 0),
        "mappings": st.session_state.base_mappings + st.session_state.get("demo_count", 0) * 4,
        "errors": st.session_state.base_errors,
    }


def get_mock_chart_data():
    """Generate realistic time series data."""
    now = datetime.now()
    data = []
    base = random.randint(50, 100)
    
    for i in range(30):
        ts = now - timedelta(minutes=15 - i * 0.5)
        val = base + random.randint(0, 5) + i
        data.append({"Time": ts, "Patients Processed": val})
    
    return data


def get_mock_logs():
    """Generate realistic log entries."""
    services = ["orchestrator", "agent-service", "mcp-server"]
    messages = [
        "Patient P001 processed successfully",
        "FHIR validation passed",
        "Gender mapped: M -> male",
        "Cache hit for mapping request",
        "Database connection pool: 5 active",
        "Workflow checkpoint saved",
        "Fetching patient data from legacy system",
        "Mapping completed in 45ms",
    ]
    
    logs = []
    now = datetime.now()
    for i in range(15):
        logs.append({
            "timestamp": (now - timedelta(seconds=i * 3)).strftime("%H:%M:%S"),
            "service": random.choice(services),
            "message": random.choice(messages),
        })
    
    return logs


def generate_synthetic_patient() -> dict:
    """Generate a synthetic patient record."""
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
    """Transform legacy data to FHIR R4 format."""
    gender_map = {"M": "male", "F": "female", "O": "other"}
    
    return {
        "resourceType": "Patient",
        "id": legacy["patient_id"],
        "meta": {"versionId": "1", "lastUpdated": datetime.now().isoformat() + "Z"},
        "identifier": [{"system": "http://hospital.example.org/mrn", "value": legacy["medical_record_number"]}],
        "name": [{"use": "official", "family": legacy["last_name"], "given": [legacy["first_name"]]}],
        "gender": gender_map.get(legacy["gender_code"], "unknown"),
        "birthDate": legacy["birth_date"],
        "telecom": [{"system": "phone", "value": legacy["phone"]}],
        "address": [{"text": legacy["address"]}]
    }


def create_pipeline_graph(current_step: int = 0) -> str:
    """Create pipeline visualization."""
    colors = []
    for i in range(4):
        if i < current_step:
            colors.append("#28a745")
        elif i == current_step:
            colors.append("#ffc107")
        else:
            colors.append("#6c757d")
    
    return """
    digraph pipeline {
        rankdir=LR;
        node [shape=box, style="filled,rounded", fontname="Arial", fontsize=12];
        Extract [fillcolor="%s", fontcolor="white"];
        Map [fillcolor="%s", fontcolor="white"];
        Validate [fillcolor="%s", fontcolor="white"];
        Save [fillcolor="%s", fontcolor="white"];
        Extract -> Map -> Validate -> Save;
    }
    """ % tuple(colors)


# =============================================================================
# Main Dashboard
# =============================================================================

def main():
    st.title("🏥 FHIR Migration Pipeline Dashboard")
    
    mode_text = "Demo Mode (Simulated Data)" if USE_MOCK_DATA else "Live Mode"
    st.markdown(f"*{mode_text}*")
    
    # Sidebar
    with st.sidebar:
        st.header("🎮 Demo Controller")
        
        if st.button("▶️ Run a Demo Migration", use_container_width=True, type="primary"):
            st.session_state.demo_running = True
            st.session_state.demo_patient = generate_synthetic_patient()
            st.session_state.demo_step = 0
            st.session_state.demo_count = st.session_state.get("demo_count", 0) + 1
            st.rerun()
        
        st.divider()
        
        # Log Viewer
        st.header("📜 Live Logs")
        logs = get_mock_logs()
        log_text = "\n".join([f"{l['timestamp']} | {l['service'][:12]:12} | {l['message']}" for l in logs])
        st.code(log_text, language="text")
        
        st.divider()
        
        # Service Status
        st.header("🔌 Services")
        st.text("🟢 Prometheus (simulated)")
        st.text("🟢 Loki (simulated)")
        st.text("🟢 Orchestrator (simulated)")
        st.text("🟢 Agent (simulated)")
        
        st.divider()
        st.markdown("[📚 GitHub Repository](https://github.com/yourusername/agentic-ehr-modernization)")
    
    # Metrics
    metrics = get_mock_metrics()
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric("📊 Patients Processed", metrics["patients"])
    with col2:
        st.metric("🔄 Agent Mappings", metrics["mappings"])
    with col3:
        st.metric("⚠️ Errors", metrics["errors"])
    
    st.divider()
    
    # Chart
    st.subheader("📈 Migration Activity (Last 15 Minutes)")
    import pandas as pd
    df = pd.DataFrame(get_mock_chart_data())
    df = df.set_index("Time")
    st.line_chart(df)
    
    st.divider()
    
    # Demo Migration
    if st.session_state.get("demo_running"):
        st.subheader("🚀 Demo Migration in Progress")
        
        patient = st.session_state.demo_patient
        step = st.session_state.get("demo_step", 0)
        
        st.graphviz_chart(create_pipeline_graph(step))
        
        steps = ["Extracting from legacy...", "Mapping to FHIR...", "Validating...", "Saving..."]
        
        if step < len(steps):
            st.info(f"⏳ Step {step + 1}/4: {steps[step]}")
            progress = st.progress(0)
            for i in range(100):
                time.sleep(0.015)
                progress.progress(i + 1)
            st.session_state.demo_step = step + 1
            st.rerun()
        else:
            st.success("✅ Migration completed!")
            
            col_left, col_right = st.columns(2)
            with col_left:
                with st.expander("📤 Legacy Data", expanded=True):
                    st.json(patient)
            with col_right:
                with st.expander("📥 FHIR Resource", expanded=True):
                    st.json(transform_to_fhir(patient))
            
            if st.button("🔄 Reset"):
                st.session_state.demo_running = False
                st.rerun()
    else:
        st.info("👈 Click **'Run a Demo Migration'** to see the pipeline!")
    
    st.divider()
    st.caption("FHIR Migration Dashboard | Deployed on Hugging Face Spaces")


if __name__ == "__main__":
    if "demo_running" not in st.session_state:
        st.session_state.demo_running = False
    if "demo_count" not in st.session_state:
        st.session_state.demo_count = 0
    main()
