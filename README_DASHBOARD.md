# FHIR Migration Dashboard

A real-time Streamlit dashboard for monitoring the agentic EHR migration system.

## Features

- 📊 **Metrics Dashboard** - Live metrics from Prometheus
- 📜 **Log Viewer** - Real-time logs from Loki
- 🚀 **Demo Controller** - Interactive migration demo
- 📋 **Data Comparison** - Side-by-side legacy vs FHIR view

## Prerequisites

Ensure these services are running locally:

| Service | URL | Purpose |
|---------|-----|---------|
| Prometheus | http://localhost:9090 | Metrics |
| Loki | http://localhost:3100 | Logs |
| Orchestrator | http://localhost:8002 | Workflow engine |
| Agent Service | http://localhost:8001 | Terminology mapping |

## Quick Start

```bash
# 1. Install dependencies
pip install -r requirements-dashboard.txt

# 2. Start backend services (if not running)
docker-compose up -d

# 3. Run the dashboard
streamlit run dashboard.py
```

## Dashboard Sections

### Metrics Cards
- **Patients Processed** - Total migrations completed
- **Agent Mappings** - Terminology mapping requests
- **Errors** - Total error count

### Live Log Viewer
- Auto-refreshes every 3 seconds
- Shows logs from all services
- JSON logs are parsed for readability

### Demo Controller
1. Click "▶️ Run a Demo Migration"
2. Watch the animated pipeline visualization
3. View the data transformation (Legacy → FHIR)

## Troubleshooting

### "No metrics available"
- Check Prometheus is running: `curl http://localhost:9090/-/healthy`
- Verify metrics exist: `curl http://localhost:9090/api/v1/query?query=up`

### "Failed to fetch logs"
- Check Loki is running: `curl http://localhost:3100/ready`
- Ensure Promtail is shipping logs

### Services show 🔴
- Start services: `docker-compose up -d`
- Check logs: `docker-compose logs [service-name]`

## Customization

Edit these variables in `dashboard.py`:

```python
PROMETHEUS_URL = "http://localhost:9090"
LOKI_URL = "http://localhost:3100"
ORCHESTRATOR_URL = "http://localhost:8002"
AGENT_URL = "http://localhost:8001"
```
