# System Architecture

A deep-dive into the technical design of the Agentic EHR Modernization Pipeline.

## Overview

This system uses a multi-agent architecture to migrate legacy healthcare data to modern FHIR R4 standards. It leverages three key patterns:

1. **MCP (Model Context Protocol)** - Secure data access layer
2. **LangGraph** - Stateful workflow orchestration
3. **A2A (Agent-to-Agent)** - Modular service communication

---

## Architecture Diagram

```mermaid
flowchart TB
    subgraph Sources["📁 Legacy Data Sources"]
        EHR[(EHR Database)]
        HL7[/"HL7v2 Messages"/]
    end

    subgraph Phase1["🔌 Phase 1: MCP Server"]
        MCP["MCP Server<br/>get_patient, search_patients"]
    end

    subgraph Phase2["🔄 Phase 2: LangGraph Orchestrator"]
        direction TB
        Supervisor["Supervisor Agent"]
        subgraph Nodes["Workflow Nodes"]
            Fetch[fetch_patient]
            Map[map_to_fhir]
            Validate[validate_fhir]
            Save[save_result]
        end
        Redis[(Redis Checkpoints)]
    end

    subgraph Phase3["🤖 Phase 3: A2A Agent"]
        Agent["Terminology Agent"]
        UMLS["UMLS API"]
        SQLite[(SQLite Fallback)]
        Cache["TTL Cache"]
    end

    subgraph Outputs["📤 Outputs"]
        FHIR[("FHIR R4 Resources")]
        Audit[(Audit Trail)]
    end

    EHR --> MCP
    HL7 --> MCP
    MCP --> Supervisor
    Supervisor --> Fetch --> Map --> Validate --> Save
    Supervisor <--> Redis
    Map <--> Agent
    Agent <--> UMLS
    Agent <--> SQLite
    Agent <--> Cache
    Save --> FHIR
    Save --> Audit
```

---

## Phase 1: MCP Server

### Purpose

The MCP Server provides a **secure, standardized interface** for accessing legacy EHR data. It wraps database operations in MCP tools that AI agents can invoke.

### Key Components

| Component | File | Description |
|-----------|------|-------------|
| Server | `mcp_server.py` | Main MCP server using `mcp` library |
| Database | `database.py` | Async PostgreSQL with `asyncpg` |
| Config | `config.py` | Pydantic settings management |

### Tools Exposed

```python
@server.tool()
async def get_patient_by_id(patient_id: str) -> dict:
    """Retrieve a single patient by ID."""
    
@server.tool()
async def search_patients(name_fragment: str, limit: int = 10) -> list:
    """Search patients by name."""
```

### Security Features

- Parameterized queries (SQL injection prevention)
- Connection pooling
- Input validation
- Structured audit logging

---

## Phase 2: LangGraph Orchestrator

### Purpose

The LangGraph Orchestrator manages the **stateful migration workflow**, handling patient batches with checkpointing for resilience.

### State Management

```python
class MigrationState(TypedDict):
    patient_ids: list[str]      # Batch of patients
    current_index: int          # Current position
    current_patient_id: str     # Active patient
    raw_data: Optional[dict]    # Legacy data
    mapped_fhir: Optional[dict] # Transformed FHIR
    validation_errors: list[str]
    audit_log: list[dict]
    is_complete: bool
```

### Workflow Graph

```
┌────────────────┐
│  fetch_patient │ ◄──────────────────────┐
└───────┬────────┘                        │
        ▼                                 │
┌────────────────┐                        │
│  map_to_fhir   │ ───► A2A Agent         │
└───────┬────────┘                        │
        ▼                                 │
┌────────────────┐                        │
│ validate_fhir  │                        │
└───────┬────────┘                        │
        │                                 │
    ┌───┴───┐                            │
    ▼       ▼                            │
[errors?] [no errors]                    │
    │       │                            │
    ▼       ▼                            │
┌─────────┐ ┌──────────┐                 │
│ human   │ │ save     │                 │
│ review  │ │ result   │                 │
└────┬────┘ └────┬─────┘                 │
     └─────┬─────┘                       │
           ▼                             │
   ┌───────────────┐                     │
   │increment_index│──── more? ──────────┘
   └───────────────┘
           │
       complete
           ▼
         [END]
```

### Checkpointing

Redis stores workflow state, enabling:
- **Resume after failure** - Pick up where we left off
- **Audit trail** - Full history of state transitions
- **Parallel processing** - Multiple workflow instances

---

## Phase 3: A2A Terminology Agent

### Purpose

The A2A Agent provides **intelligent clinical code mapping** using a three-tier strategy:

1. **Cache** - In-memory TTL cache for fast lookups
2. **UMLS API** - Authoritative medical terminology service
3. **SQLite Fallback** - Local database for common mappings

### Request Flow

```
Request ──► Cache Hit? ──► Return cached result
              │ No
              ▼
         UMLS API ──► Success? ──► Cache & Return
              │ No
              ▼
         SQLite DB ──► Found? ──► Return fallback
              │ No
              ▼
         Return "no mapping"
```

### API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/map` | POST | Map a clinical code |
| `/capabilities` | GET | Service discovery |
| `/health` | GET | Liveness probe |
| `/metrics` | GET | Prometheus metrics |

### Example Request

```json
POST /map
{
  "concept": "gender",
  "source_system": "HL7v2",
  "source_code": "M",
  "target_system": "http://hl7.org/fhir/administrative-gender"
}
```

### Example Response

```json
{
  "success": true,
  "target_code": "male",
  "target_display": "Male",
  "source": "cache",
  "cached": true
}
```

---

## Data Flow Summary

```
Legacy EHR Database
        │
        ▼ (MCP tool call)
   MCP Server
        │
        ▼ (raw patient data)
  LangGraph Orchestrator
        │
        ├──► A2A Agent (gender, codes)
        │         │
        │         ▼
        │    UMLS / SQLite
        │         │
        ◄─────────┘ (mapped codes)
        │
        ▼ (FHIR validation)
   fhir.resources
        │
        ▼ (save)
   FHIR R4 JSON + Audit Trail
```

---

## Design Decisions

### Why MCP?

- Standardized tool interface for LLMs
- Security boundary around data access
- Easy to extend with new tools

### Why LangGraph?

- First-class state management
- Built-in checkpointing
- Conditional edges for complex flows
- Type-safe with TypedDict

### Why A2A Pattern?

- Modular, replaceable services
- Independent scaling
- Clear API contracts
- Easy testing/mocking

---

## Observability

All components emit:

- **Structured logs** (JSON via structlog)
- **Prometheus metrics** (request counts, latencies)
- **Audit events** (stored in PostgreSQL)

This enables comprehensive monitoring via Grafana dashboards.

---

## Security Considerations

| Layer | Measure |
|-------|---------|
| Data Access | Parameterized queries, input validation |
| API | Bearer token authentication |
| Secrets | Environment variables, no hardcoding |
| Audit | Immutable event log |
| Containers | Non-root users |

---

## Future Enhancements

- [ ] OMOP CDM output support
- [ ] Batch parallelization
- [ ] Message queue integration (Kafka)
- [ ] SMART on FHIR authentication
- [ ] Additional terminology agents (RxNorm, ICD-10)
