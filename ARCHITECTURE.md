# Agentic EHR Modernization - Architecture Diagram

```mermaid
flowchart TB
    %% =====================
    %% Data Sources
    %% =====================
    subgraph Sources["📁 Legacy Data Sources"]
        EHR[(EHR Database<br/>PostgreSQL)]
        HL7[/"HL7v2<br/>Messages"/]
    end

    %% =====================
    %% Core Pipeline
    %% =====================
    subgraph Pipeline["🔄 Agentic Migration Pipeline"]
        direction TB
        
        MCP["🔌 MCP Server<br/><i>get_patient, search_patients</i>"]
        
        subgraph Orchestrator["🧠 LangGraph Orchestrator"]
            Supervisor["Supervisor Agent"]
            Fetch[fetch_patient]
            Map[map_to_fhir]
            Validate[validate_fhir]
            Save[save_result]
            
            Fetch --> Map --> Validate --> Save
        end
        
        Agent["🤖 A2A Terminology Agent<br/><i>FastAPI + UMLS</i>"]
        Redis[(Redis<br/>Checkpoints)]
    end

    %% =====================
    %% Outputs
    %% =====================
    subgraph Outputs["📤 Standardized Outputs"]
        FHIR[("FHIR R4<br/>Patient Resources")]
        Audit[(Audit Trail<br/>PostgreSQL)]
    end

    %% =====================
    %% Observability
    %% =====================
    subgraph Observability["📊 Observability Stack"]
        Dashboard["📈 Streamlit<br/>Dashboard"]
        Prometheus["Prometheus"]
        Grafana["Grafana"]
        Loki["Loki<br/>Logs"]
    end

    %% =====================
    %% Connections
    %% =====================
    EHR -->|"queries"| MCP
    HL7 -->|"parses"| MCP
    MCP -->|"calls tool"| Orchestrator
    Supervisor <-->|"state"| Redis
    Map -->|"delegates mapping"| Agent
    Agent -->|"returns FHIR code"| Map
    Save -->|"writes"| FHIR
    Save -->|"logs"| Audit
    
    FHIR -->|"visualizes"| Dashboard
    Audit -->|"visualizes"| Dashboard
    Pipeline -->|"scrapes metrics"| Prometheus
    Prometheus -->|"powers"| Grafana
    Pipeline -->|"ships logs"| Loki
    Loki -->|"feeds"| Grafana

    %% =====================
    %% Styling
    %% =====================
    classDef source fill:#2d3748,stroke:#4a5568,color:#fff
    classDef service fill:#3182ce,stroke:#2b6cb0,color:#fff
    classDef agent fill:#805ad5,stroke:#6b46c1,color:#fff
    classDef output fill:#38a169,stroke:#2f855a,color:#fff
    classDef monitor fill:#dd6b20,stroke:#c05621,color:#fff
    
    class EHR,HL7 source
    class MCP,Fetch,Map,Validate,Save,Supervisor service
    class Agent agent
    class FHIR,Audit output
    class Dashboard,Prometheus,Grafana,Loki monitor
```
