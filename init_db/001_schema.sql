-- =============================================================================
-- EHR Database Schema and Sample Data
-- =============================================================================
-- This script initializes the patients table with sample data for testing.
-- Run automatically by PostgreSQL on first container start.

-- Create patients table
CREATE TABLE IF NOT EXISTS patients (
    patient_id VARCHAR(50) PRIMARY KEY,
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    date_of_birth DATE,
    gender VARCHAR(10),
    medical_record_number VARCHAR(50) UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for search performance
CREATE INDEX IF NOT EXISTS idx_patients_first_name ON patients (LOWER(first_name));
CREATE INDEX IF NOT EXISTS idx_patients_last_name ON patients (LOWER(last_name));
CREATE INDEX IF NOT EXISTS idx_patients_mrn ON patients (medical_record_number);

-- Insert sample patient data
INSERT INTO patients (patient_id, first_name, last_name, date_of_birth, gender, medical_record_number)
VALUES
    ('P001', 'John', 'Smith', '1985-03-15', 'Male', 'MRN-2024-001'),
    ('P002', 'Jane', 'Doe', '1990-07-22', 'Female', 'MRN-2024-002'),
    ('P003', 'Robert', 'Johnson', '1978-11-08', 'Male', 'MRN-2024-003'),
    ('P004', 'Emily', 'Williams', '1995-01-30', 'Female', 'MRN-2024-004'),
    ('P005', 'Michael', 'Brown', '1982-06-12', 'Male', 'MRN-2024-005'),
    ('P006', 'Sarah', 'Davis', '1988-09-25', 'Female', 'MRN-2024-006'),
    ('P007', 'David', 'Miller', '1975-04-18', 'Male', 'MRN-2024-007'),
    ('P008', 'Jennifer', 'Wilson', '1992-12-03', 'Female', 'MRN-2024-008'),
    ('P009', 'James', 'Moore', '1980-08-27', 'Male', 'MRN-2024-009'),
    ('P010', 'Lisa', 'Taylor', '1987-02-14', 'Female', 'MRN-2024-010'),
    ('P011', 'William', 'Anderson', '1970-05-20', 'Male', 'MRN-2024-011'),
    ('P012', 'Mary', 'Thomas', '1993-10-11', 'Female', 'MRN-2024-012'),
    ('P013', 'Richard', 'Jackson', '1983-07-09', 'Male', 'MRN-2024-013'),
    ('P014', 'Patricia', 'White', '1991-03-28', 'Female', 'MRN-2024-014'),
    ('P015', 'Joseph', 'Harris', '1976-11-15', 'Male', 'MRN-2024-015'),
    ('P016', 'Elizabeth', 'Martin', '1989-08-06', 'Female', 'MRN-2024-016'),
    ('P017', 'Thomas', 'Garcia', '1984-01-23', 'Male', 'MRN-2024-017'),
    ('P018', 'Barbara', 'Martinez', '1994-06-17', 'Female', 'MRN-2024-018'),
    ('P019', 'Charles', 'Robinson', '1979-09-04', 'Male', 'MRN-2024-019'),
    ('P020', 'Susan', 'Clark', '1986-04-29', 'Female', 'MRN-2024-020'),
    -- Additional patients with common name patterns for search testing
    ('P021', 'John', 'Williams', '1981-02-10', 'Male', 'MRN-2024-021'),
    ('P022', 'John', 'Davis', '1973-07-14', 'Male', 'MRN-2024-022'),
    ('P023', 'Mary', 'Smith', '1996-11-22', 'Female', 'MRN-2024-023'),
    ('P024', 'Mary', 'Johnson', '1988-05-08', 'Female', 'MRN-2024-024'),
    ('P025', 'James', 'Smith', '1990-12-30', 'Male', 'MRN-2024-025')
ON CONFLICT (patient_id) DO NOTHING;

-- Create function to update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

-- Create trigger for automatic timestamp updates
DROP TRIGGER IF EXISTS update_patients_updated_at ON patients;
CREATE TRIGGER update_patients_updated_at
    BEFORE UPDATE ON patients
    FOR EACH ROW
    EXECUTE FUNCTION update_updated_at_column();

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'EHR database initialized with % patients', (SELECT COUNT(*) FROM patients);
END $$;
