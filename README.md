<p align="center">
  <img src="https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python">
  <img src="https://img.shields.io/badge/LangGraph-0.2+-FF6B6B?style=for-the-badge&logo=langchain&logoColor=white" alt="LangGraph">
  <img src="https://img.shields.io/badge/FastAPI-0.115+-009688?style=for-the-badge&logo=fastapi&logoColor=white" alt="FastAPI">
  <img src="https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit">
  <img src="https://img.shields.io/badge/Docker-Ready-2496ED?style=for-the-badge&logo=docker&logoColor=white" alt="Docker">
  <img src="https://img.shields.io/badge/FHIR-R4-E34F26?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAyNCAyNCI+PHBhdGggZmlsbD0id2hpdGUiIGQ9Ik0xMiAyTDIgN2wxMCA1IDEwLTV6Ii8+PC9zdmc+" alt="FHIR">
</p>

<h1 align="center">🏥 Agentic EHR Modernization Pipeline</h1>

<p align="center">
  <strong>Transform legacy healthcare data to modern FHIR standards using AI agents</strong>
</p>

<p align="center">
  An open-source, production-ready pipeline leveraging <strong>LangGraph</strong> orchestration, <strong>MCP servers</strong>, and <strong>A2A agent protocols</strong> to automate the migration of Electronic Health Records to HL7 FHIR R4 format.
</p>

---

## 🎬 Live Demo

<!-- 
📹 PLACEHOLDER: Replace with your own animated GIF
To create a GIF of your dashboard:
1. Run the dashboard: streamlit run dashboard_standalone.py
2. Use a screen recorder (like ScreenToGif or LICEcap)
3. Record the demo migration flow
4. Save as 'demo.gif' and update the path below
-->

<p align="center">
  <img src="assets/demo.gif" alt="Dashboard Demo" width="800">
  <br>
  <em>Interactive Streamlit dashboard showing real-time migration progress</em>
</p>

> 🚀 **Try it live:** [Launch Demo Dashboard](https://your-streamlit-app.streamlit.app) *(Replace with your hosted URL)*

---

## 🏗️ Architecture

```mermaid
flowchart LR
    subgraph Sources["📁 Legacy Data"]
        EHR[(EHR Database)]
        HL7[HL7v2 Messages]
    end
    
    subgraph Phase1["🔌 Phase 1: Data Access"]
        MCP[MCP Server<br/>Python + asyncpg]
    end
    
    subgraph Phase2["🔄 Phase 2: Orchestration"]
        LG[LangGraph<br/>Stateful Workflow]
        Redis[(Redis<br/>Checkpoints)]
    end
    
    subgraph Phase3["🤖 Phase 3: A2A Agent"]
        Agent[Terminology Agent<br/>FastAPI + UMLS]
        Cache[(TTL Cache)]
        SQLite[(SQLite<br/>Fallback)]
    end
    
    subgraph Outputs["📤 Outputs"]
        FHIR[FHIR R4<br/>Patient Resources]
        Audit[(Audit Trail)]
    end
    
    subgraph Monitoring["📊 Observability"]
        Dashboard[Streamlit<br/>Dashboard]
        Prometheus[Prometheus]
        Grafana[Grafana]
    end
    
    EHR --> MCP
    HL7 --> MCP
    MCP --> LG
    LG <--> Redis
    LG --> Agent
    Agent <--> Cache
    Agent <--> SQLite
    Agent --> LG
    LG --> FHIR
    LG --> Audit
    FHIR --> Dashboard
    Prometheus --> Grafana
    
    style MCP fill:#4CAF50,color:#fff
    style LG fill:#FF6B6B,color:#fff
    style Agent fill:#2196F3,color:#fff
    style Dashboard fill:#FF4B4B,color:#fff
```

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| 🤖 **Agentic Workflow** | LangGraph-powered stateful orchestration with checkpointing |
| 🔌 **MCP Integration** | Model Context Protocol for secure legacy data access |
| 🧠 **Smart Terminology Mapping** | UMLS API integration with intelligent fallback strategies |
| 🔄 **A2A Protocol** | Agent-to-Agent communication for modular, scalable design |
| ✅ **FHIR R4 Validation** | Automatic validation using `fhir.resources` library |
| 📊 **Real-time Dashboard** | Streamlit-based visualization with live metrics |
| 🔐 **Production Security** | API key auth, secrets management, audit logging |
| 📈 **Full Observability** | Prometheus metrics, Grafana dashboards, Loki logs |
| 🐳 **Container Ready** | Docker Compose for one-command deployment |

---

## 🛠️ Tech Stack

<table>
<tr>
<td align="center" width="120">
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/python/python-original.svg" width="48" height="48" alt="Python" />
<br><strong>Python 3.12</strong>
</td>
<td align="center" width="120">
<img src="https://avatars.githubusercontent.com/u/126733545" width="48" height="48" alt="LangGraph" />
<br><strong>LangGraph</strong>
</td>
<td align="center" width="120">
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/fastapi/fastapi-original.svg" width="48" height="48" alt="FastAPI" />
<br><strong>FastAPI</strong>
</td>
<td align="center" width="120">
<img src="https://streamlit.io/images/brand/streamlit-mark-color.svg" width="48" height="48" alt="Streamlit" />
<br><strong>Streamlit</strong>
</td>
<td align="center" width="120">
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/redis/redis-original.svg" width="48" height="48" alt="Redis" />
<br><strong>Redis</strong>
</td>
<td align="center" width="120">
<img src="https://cdn.jsdelivr.net/gh/devicons/devicon/icons/postgresql/postgresql-original.svg" width="48" height="48" alt="PostgreSQL" />
<br><strong>PostgreSQL</strong>
</td>
</tr>
</table>

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- pip or Poetry

### Installation

```bash
# 1️⃣ Clone the repository
git clone https://github.com/yourusername/agentic-ehr-modernization.git
cd agentic-ehr-modernization

# 2️⃣ Install dependencies
pip install -r requirements.txt
pip install -r requirements-dashboard.txt

# 3️⃣ Run the demo dashboard
streamlit run dashboard_standalone.py
```

🎉 **That's it!** Open http://localhost:8501 and click "Run a Demo Migration"

---

## 📦 Project Structure

```
agentic-ehr-modernization/
│
├── 📁 orchestrator/          # Phase 2: LangGraph workflow
│   ├── graph.py              # State graph definition
│   ├── nodes.py              # Workflow nodes
│   ├── mapping.py            # FHIR transformation logic
│   └── agent_client.py       # A2A agent integration
│
├── 📁 agent/                 # Phase 3: Terminology mapping service
│   ├── main.py               # FastAPI application
│   ├── mapping_service.py    # Core mapping logic
│   ├── umls_client.py        # UMLS API client
│   └── database.py           # SQLite fallback
│
├── 📁 config/                # Configuration files
│   ├── prometheus/           # Metrics & alerts
│   ├── grafana/              # Dashboards
│   └── nginx/                # Reverse proxy
│
├── 📁 scripts/               # Operational scripts
│   ├── retry_failed_patients.py
│   ├── generate_migration_report.py
│   └── emergency_pause.py
│
├── 📄 mcp_server.py          # Phase 1: MCP data access
├── 📄 dashboard_standalone.py # Streamlit dashboard
├── 📄 docker-compose.yml     # Full stack deployment
├── 📄 OPERATIONS.md          # Runbook & procedures
└── 📄 README.md              # You are here!
```

---

## 📈 How It Works

<table>
<tr>
<td width="80" align="center"><h3>1️⃣</h3></td>
<td>
<strong>Extract</strong><br/>
The MCP Server connects to legacy EHR databases and exposes patient data through a standardized protocol.
</td>
</tr>
<tr>
<td align="center"><h3>2️⃣</h3></td>
<td>
<strong>Orchestrate</strong><br/>
LangGraph manages the stateful workflow: fetch → map → validate → save, with automatic checkpointing.
</td>
</tr>
<tr>
<td align="center"><h3>3️⃣</h3></td>
<td>
<strong>Transform</strong><br/>
The A2A Agent maps legacy codes (HL7v2) to FHIR standards using UMLS API with intelligent caching.
</td>
</tr>
<tr>
<td align="center"><h3>4️⃣</h3></td>
<td>
<strong>Validate & Save</strong><br/>
FHIR resources are validated against R4 specs and saved with a complete audit trail.
</td>
</tr>
</table>

---

## 🤝 Contributing

We welcome contributions! Here's how to get started:

1. **Fork** the repository
2. **Create** a feature branch (`git checkout -b feature/amazing-feature`)
3. **Commit** your changes (`git commit -m 'Add amazing feature'`)
4. **Push** to the branch (`git push origin feature/amazing-feature`)
5. **Open** a Pull Request

Please read our [Contributing Guidelines](CONTRIBUTING.md) for details.

---

## ⚠️ Disclaimer

> **IMPORTANT:** This project is designed for **demonstration and educational purposes only**.
> 
> - All patient data used in demos is **100% synthetic** (generated via Faker)
> - This is **NOT certified for clinical use** or production healthcare environments
> - No real PHI (Protected Health Information) should be processed without proper compliance review
> - Always consult healthcare IT compliance experts before deploying in clinical settings

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<p align="center">
  Made with ❤️ for the healthcare interoperability community
  <br><br>
  <a href="#top">⬆️ Back to Top</a>
</p>
