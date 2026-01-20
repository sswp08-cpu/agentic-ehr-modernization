-- =============================================================================
-- Audit Events Schema
-- =============================================================================
-- Centralized audit trail for the FHIR Migration Pipeline.
-- Immutable records of all actions across all services.

-- Create audit_events table
CREATE TABLE IF NOT EXISTS audit_events (
    id SERIAL PRIMARY KEY,
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    patient_id VARCHAR(50),
    action TEXT NOT NULL,
    service VARCHAR(50) NOT NULL,
    outcome VARCHAR(20) NOT NULL CHECK (outcome IN ('success', 'failed', 'pending', 'skipped')),
    details JSONB,
    request_id VARCHAR(100),
    duration_ms INTEGER,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_audit_timestamp ON audit_events(timestamp DESC);
CREATE INDEX IF NOT EXISTS idx_audit_patient_id ON audit_events(patient_id);
CREATE INDEX IF NOT EXISTS idx_audit_service ON audit_events(service);
CREATE INDEX IF NOT EXISTS idx_audit_outcome ON audit_events(outcome);
CREATE INDEX IF NOT EXISTS idx_audit_patient_timestamp ON audit_events(patient_id, timestamp DESC);

-- Composite index for report queries
CREATE INDEX IF NOT EXISTS idx_audit_report ON audit_events(timestamp, outcome, service);

-- View for failed events (used by retry script)
CREATE OR REPLACE VIEW failed_events AS
SELECT DISTINCT patient_id, MAX(timestamp) as last_failure, COUNT(*) as failure_count
FROM audit_events
WHERE outcome = 'failed'
  AND patient_id IS NOT NULL
GROUP BY patient_id
ORDER BY last_failure DESC;

-- View for daily summary (used by report script)
CREATE OR REPLACE VIEW daily_summary AS
SELECT 
    DATE(timestamp) as date,
    service,
    outcome,
    COUNT(*) as count,
    COUNT(DISTINCT patient_id) as unique_patients
FROM audit_events
GROUP BY DATE(timestamp), service, outcome
ORDER BY date DESC, service, outcome;

-- Function to insert audit event
CREATE OR REPLACE FUNCTION insert_audit_event(
    p_patient_id VARCHAR(50),
    p_action TEXT,
    p_service VARCHAR(50),
    p_outcome VARCHAR(20),
    p_details JSONB DEFAULT NULL,
    p_request_id VARCHAR(100) DEFAULT NULL,
    p_duration_ms INTEGER DEFAULT NULL
) RETURNS INTEGER AS $$
DECLARE
    v_id INTEGER;
BEGIN
    INSERT INTO audit_events (patient_id, action, service, outcome, details, request_id, duration_ms)
    VALUES (p_patient_id, p_action, p_service, p_outcome, p_details, p_request_id, p_duration_ms)
    RETURNING id INTO v_id;
    
    RETURN v_id;
END;
$$ LANGUAGE plpgsql;

-- Grant permissions (adjust as needed)
-- GRANT SELECT, INSERT ON audit_events TO app_user;
-- GRANT USAGE, SELECT ON SEQUENCE audit_events_id_seq TO app_user;

-- Sample data for testing
INSERT INTO audit_events (patient_id, action, service, outcome, details) VALUES
('P001', 'fetch_patient', 'mcp-server', 'success', '{"source": "supabase"}'),
('P001', 'map_to_fhir', 'orchestrator', 'success', '{"gender": "male"}'),
('P001', 'validate_fhir', 'orchestrator', 'success', NULL),
('P001', 'save_result', 'orchestrator', 'success', '{"file": "P001_fhir.json"}'),
('P002', 'fetch_patient', 'mcp-server', 'success', '{"source": "supabase"}'),
('P002', 'map_to_fhir', 'orchestrator', 'failed', '{"error": "Missing required field"}')
ON CONFLICT DO NOTHING;
