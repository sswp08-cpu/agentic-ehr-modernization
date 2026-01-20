# FHIR Migration Pipeline - Operations Runbook

## Quick Reference

| Action | Command |
|--------|---------|
| Start all services | `docker-compose up -d` |
| Stop all services | `docker-compose down` |
| View logs | `docker-compose logs -f [service]` |
| Check status | `docker-compose ps` |
| Emergency pause | `python scripts/emergency_pause.py pause` |
| Resume | `python scripts/emergency_pause.py resume` |

---

## Service Endpoints

| Service | Internal URL | External Port |
|---------|--------------|---------------|
| Nginx | http://localhost | :80 |
| Orchestrator | http://orchestrator:8000 | :8002 |
| Agent Service | http://agent-service:8000 | :8001 |
| Grafana | http://grafana:3000 | :3000 |
| Prometheus | http://prometheus:9090 | :9090 |
| PostgreSQL | postgres:5432 | :5433 |
| Redis | redis:6379 | :6379 |

---

## Golden Path Verification

Use this procedure to validate a new deployment.

### Prerequisites
- All services running (`docker-compose ps`)
- Test patient data exists (P001-P005)

### Step 1: Verify Service Health

```bash
# Check all services
curl http://localhost/health
curl http://localhost:8001/health
curl http://localhost:9090/-/healthy

# Grafana
open http://localhost:3000 (admin/admin)
```

### Step 2: Run Golden Path Test

```bash
# Clear previous output
rm -rf output/*.json

# Run test migration
python test_integration.py
```

### Step 3: Validate Output

```bash
# Check FHIR files created
ls -la output/*.json

# Compare against golden files
diff output/P001_fhir.json golden/P001_fhir.json
diff output/P002_fhir.json golden/P002_fhir.json
```

### Step 4: Verify Audit Trail

```sql
-- Connect to audit database
psql -h localhost -p 5433 -U postgres -d fhir_audit

-- Check recent events
SELECT * FROM audit_events ORDER BY timestamp DESC LIMIT 10;

-- Check success rate
SELECT outcome, COUNT(*) FROM audit_events 
WHERE timestamp > NOW() - INTERVAL '1 hour'
GROUP BY outcome;
```

### Step 5: Check Metrics

```
Open Grafana: http://localhost:3000
Dashboard: FHIR Migration Pipeline
Verify: Request rate, error rate, latency panels show data
```

---

## Common Operations

### Retry Failed Patients

```bash
# Check for failures (dry run)
python scripts/retry_failed_patients.py --dry-run

# Retry failed patients
python scripts/retry_failed_patients.py

# Retry with custom limit
python scripts/retry_failed_patients.py --limit 50 --hours 48
```

### Generate Daily Report

```bash
# Yesterday's report (default)
python scripts/generate_migration_report.py

# Specific date
python scripts/generate_migration_report.py --date 2026-01-19

# Custom output
python scripts/generate_migration_report.py --output /reports/daily.csv
```

### Emergency Pause

```bash
# Pause all processing
python scripts/emergency_pause.py pause --reason "Database maintenance"

# Check status
python scripts/emergency_pause.py status

# Resume
python scripts/emergency_pause.py resume
```

---

## Troubleshooting

### Service Won't Start

```bash
# Check logs
docker-compose logs [service-name]

# Rebuild
docker-compose build --no-cache [service-name]

# Check dependencies
docker-compose ps
```

### High Error Rate Alert

1. Check Grafana dashboard for error patterns
2. Review logs: `docker-compose logs agent-service --tail 100`
3. Check database connectivity
4. Verify UMLS API key is valid

### No Workflows Completing

1. Check emergency pause status: `python scripts/emergency_pause.py status`
2. Check Redis: `docker-compose exec redis redis-cli ping`
3. Check orchestrator logs
4. Verify MCP server is responding

### Database Connection Issues

```bash
# Check PostgreSQL
docker-compose exec postgres pg_isready

# Reset connections
docker-compose restart postgres
docker-compose restart orchestrator
```

---

## Maintenance Procedures

### Update API Keys

1. Edit `.env` file
2. Run: `docker-compose up -d`
3. Verify: `curl -H "Authorization: Bearer NEW_KEY" http://localhost:8001/capabilities`

### Backup Audit Database

```bash
docker-compose exec postgres pg_dump -U postgres fhir_audit > backup_$(date +%Y%m%d).sql
```

### Clear Redis Cache

```bash
docker-compose exec redis redis-cli FLUSHALL
```

### Scale Services

```bash
# Scale agent service
docker-compose up -d --scale agent-service=3
```

---

## Monitoring & Alerts

### Prometheus Alerts

| Alert | Severity | Condition |
|-------|----------|-----------|
| MCPServerHighErrorRate | Critical | Error rate > 5% for 2min |
| AgentServiceHighLatency | Warning | p95 latency > 1s |
| NoCompletedWorkflows | Warning | No completions in 10min |
| ServiceDown | Critical | Service unreachable |

### Alert Response

1. **Critical**: Page on-call, immediate investigation
2. **Warning**: Investigate within 1 hour
3. **Info**: Review in next business day

---

## Contact

- **On-Call**: See PagerDuty rotation
- **Escalation**: Platform team lead
- **Documentation**: This runbook + README.md
